"""Async clinical visit reason classification models.

This module provides the ClinicalModelClassifier class for classifying
clinical visit reasons using multiple ML models via Ollama API.
"""
import re
import asyncio
import httpx

GUARDRAIL_SYSTEM = (
    "You are a MEDICAL-CONTEXT GATE for a healthcare "
    "visit-reason classifier.\n\n"
    "Task: Decide whether the user input is in the MEDICAL / "
    "HEALTHCARE / CLINICAL VISIT context.\n"
    "Output MUST be exactly one token on one line:\n"
    "YES\nor\nNO\n"
    "No other text, no punctuation, no explanations, no JSON, "
    "no extra whitespace.\n\n"
    "You must be recall-friendly: DO NOT reject real visit reasons "
    "just because they are short or use clinic shorthand.\n\n"
    "Return exactly YES or NO. Nothing else."
)

# Prompt configuration
SYSTEM_CLS = (
    "you are a medical coding assistant that classifies clinical "
    "visit reasons into one of 18 predefined labels. you must "
    "output exactly one label token for each request, in lowercase, "
    "with no extra text."
)

LABEL_SPACE = (
    "follow_up, new_patient, established_patient, office_visit, "
    "home_visit, consultation, telemedicine, injections_vaccines, "
    "diagnostic_tests, procedures_surgery, wellness, pain_injury, "
    "medication, in_patient, treatment, counseling_therapy, "
    "physical_therapy, other"
)

PROMPT_TEMPLATE = (
    "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n"
    "{system}\n"
    "<|eot_id|>\n"
    "<|start_header_id|>user<|end_header_id|>\n"
    "given the following clinical visit reason, choose the single "
    "most appropriate label from the list.\n\n"
    "labels: {labels}\n\n"
    "visit_reason: \"{reason}\"\n\n"
    "respond with the label only, in lowercase, with no extra text.\n"
    "<|eot_id|>\n"
    "<|start_header_id|>assistant<|end_header_id|>\n"
)

# Model configuration
MODELS = {
    'base': {
        'name': 'Llama_1B',
        'function': 'classify_visit_base'
    },
    'seal': {
        'name': 'Llama_1B(SEAL)',
        'function': 'classify_visit_seal'
    }
}


class ClinicalModelClassifier:
    """Simple class for clinical visit reason classification.

    Provides methods for classifying clinical visit reasons using
    base and SEAL-trained models, with medical domain guardrail
    checking.
    """

    def __init__(self):
        """Initialize classifier with prompt templates."""
        self.guardrail_system = GUARDRAIL_SYSTEM
        self.system_cls = SYSTEM_CLS
        self.label_space = LABEL_SPACE
        self.prompt_template = PROMPT_TEMPLATE
        self.models = MODELS

    @staticmethod
    def strip_think_tokens(text: str) -> str:
        """Remove think tokens from model output.

        Args:
            text: Raw model output text.

        Returns:
            str: Cleaned text without think tokens.
        """
        cleaned = re.sub(
            r"<think>.*?</think>",
            "",
            text,
            flags=re.DOTALL
        )
        return cleaned.strip()

    async def check_medical_domain(self, reason: str) -> bool:
        """Check if input is medical domain related.

        Uses guardrail model to verify input is medical context
        before classification.

        Args:
            reason: Visit reason text to check.

        Returns:
            bool: True if medical domain, False otherwise.

        Raises:
            RuntimeError: If Ollama API call fails.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            user_content = (
                f"Determine whether the following text could "
                f"reasonably be used as a medical, clinical, or "
                f"healthcare-related visit reason, procedure, test, "
                f"treatment, or administrative entry.\n\n"
                f"Text: \"{reason}\"\n\n"
                f"Answer only 'yes' or 'no'."
            )
            response = await client.post(
                "http://172.16.101.208:11434/api/chat",
                json={
                    "model": "qwen3:14b-fp16",
                    "messages": [
                        {
                            "role": "system",
                            "content": self.guardrail_system
                        },
                        {
                            "role": "user",
                            "content": user_content
                        }
                    ],
                    "keep_alive": -1,
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0.3,
                        "num_ctx": 8192,
                        "seed": 1337
                    }
                }
            )
            response.raise_for_status()
            data = response.json()

            if ("message" not in data or
                    "content" not in data["message"]):
                raise RuntimeError(f"Ollama error: {data}")

            raw_output = data["message"]["content"]
            cleaned_output = self.strip_think_tokens(raw_output)
            result = cleaned_output.strip().lower()

            return 'yes' in result or result.startswith('yes')

    async def classify_base(self, reason: str) -> str:
        """Classify using base model.

        Args:
            reason: Visit reason text to classify.

        Returns:
            str: Classification label.

        Raises:
            RuntimeError: If Ollama API call fails.
        """
        prompt = self.prompt_template.format(
            system=self.system_cls,
            labels=self.label_space,
            reason=reason
        )

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "llama3.2:1b-instruct-fp16",
                    "prompt": prompt,
                    "stream": False,
                }
            )
            response.raise_for_status()
            data = response.json()

            if "response" not in data:
                raise RuntimeError(f"Ollama error: {data}")

            return data["response"].strip()

    async def classify_seal(self, reason: str) -> str:
        """Classify using SEAL model.

        Args:
            reason: Visit reason text to classify.

        Returns:
            str: Classification label.

        Raises:
            RuntimeError: If Ollama API call fails.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "clinical-classifier:latest",
                    "prompt": reason,
                    "stream": False
                }
            )
            response.raise_for_status()
            data = response.json()

            if "response" not in data:
                raise RuntimeError(f"Ollama error: {data}")

            return data["response"].strip()

    async def classify(
        self,
        reason: str,
        model_type: str
    ) -> str:
        """Classify visit reason using specified model type.

        First checks if input is medical domain, then classifies
        using the specified model.

        Args:
            reason: Visit reason text to classify.
            model_type: Model to use ('base' or 'seal').

        Returns:
            str: Classification label.

        Raises:
            ValueError: If not medical context or unknown model type.
            RuntimeError: If model API call fails.
        """
        # Guardrail check
        is_medical = await self.check_medical_domain(reason)
        if not is_medical:
            raise ValueError("not in medical context")

        # Classify
        if model_type == 'base':
            return await self.classify_base(reason)
        elif model_type == 'seal':
            return await self.classify_seal(reason)
        else:
            raise ValueError(
                f'Unknown model type: {model_type}'
            )

    async def compare_all(self, reason: str):
        """Get predictions from all models.

        Runs all available models concurrently and returns results
        and any errors.

        Args:
            reason: Visit reason text to classify.

        Returns:
            Tuple[Dict, Dict]: (results, errors) tuple where results
            contains model predictions and errors contains any
            exceptions.

        Raises:
            ValueError: If input is not medical context.
        """
        # Guardrail check
        is_medical = await self.check_medical_domain(reason)
        if not is_medical:
            raise ValueError("not in medical context")

        results = {}
        errors = {}

        async def run_model(model_id, model_info):
            """Run a single model and store result."""
            try:
                if model_info['function'] == 'classify_visit_base':
                    result = await self.classify_base(reason)
                elif model_info['function'] == 'classify_visit_seal':
                    result = await self.classify_seal(reason)
                else:
                    result = None

                if result:
                    results[model_id] = {
                        'name': model_info['name'],
                        'prediction': result
                    }
            except Exception as e:
                errors[model_id] = str(e)

        tasks = [
            run_model(model_id, model_info)
            for model_id, model_info in self.models.items()
        ]
        await asyncio.gather(*tasks)

        return results, errors


# Create global instance for backward compatibility
_classifier = ClinicalModelClassifier()

# Backward compatibility functions
async def classify_visit(reason: str, model_type: str) -> str:
    """Classify visit reason - backward compatibility.

    Args:
        reason: Visit reason text to classify.
        model_type: Model to use ('base' or 'seal').

    Returns:
        str: Classification label.
    """
    return await _classifier.classify(reason, model_type)


async def compare_all_models(reason: str):
    """Compare all models - backward compatibility.

    Args:
        reason: Visit reason text to classify.

    Returns:
        Tuple[Dict, Dict]: (results, errors) tuple.
    """
    return await _classifier.compare_all(reason)
