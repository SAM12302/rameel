"""Excel data loading utilities.

This module provides the ExcelLoader class for loading and accessing
data from Excel files used for clinical and VLM data.
"""
import os
import pandas as pd


class ExcelLoader:
    """Manages Excel file loading and data access.

    Handles loading of clinical Excel data and VLM Excel data,
    with lazy loading and caching.
    """

    def __init__(
        self,
        excel_path: str = None,
        vlm_excel_path: str = None
    ):
        """Initialize Excel loader with file paths.

        Args:
            excel_path: Path to clinical Excel file. If None, uses
                       default path.
            vlm_excel_path: Path to VLM Excel file. If None, uses
                           default path.
        """
        if excel_path is None:
            excel_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'data',
                'Holdout.xlsx'
            )
        if vlm_excel_path is None:
            vlm_excel_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'data',
                'holdout_driving.xlsx'
            )

        self._excel_path = os.path.abspath(excel_path)
        self._vlm_excel_path = os.path.abspath(vlm_excel_path)
        self._excel_data = None
        self._vlm_excel_data = None

    def load_excel_data(self) -> bool:
        """Load Excel data into memory.

        Returns:
            bool: True if loaded successfully, False otherwise.
        """
        try:
            if not os.path.exists(self._excel_path):
                print(
                    f"ERROR: Excel file not found: "
                    f"{self._excel_path}"
                )
                return False

            df = pd.read_excel(self._excel_path)
            df = df.dropna(subset=['clean_reason', 'Unnamed: 3'])
            self._excel_data = df
            print(
                f"Successfully loaded Excel data: {len(df)} rows"
            )
            return True
        except Exception as e:
            print(f"ERROR loading Excel file: {e}")
            return False

    def load_vlm_excel_data(self) -> bool:
        """Load VLM Excel data into memory.

        Returns:
            bool: True if loaded successfully, False otherwise.
        """
        try:
            if not os.path.exists(self._vlm_excel_path):
                print(
                    f"ERROR: VLM Excel file not found: "
                    f"{self._vlm_excel_path}"
                )
                return False

            df = pd.read_excel(self._vlm_excel_path)
            self._vlm_excel_data = df
            print(
                f"Successfully loaded VLM Excel data: "
                f"{len(df)} rows"
            )
            return True
        except Exception as e:
            print(f"ERROR loading VLM Excel file: {e}")
            return False

    def get_excel_data_list(self):
        """Get list of clean_reason options from Excel file.

        Returns:
            Optional[List[Dict]]: List of dictionaries with index,
            clean_reason, and category. None if loading fails.
        """
        if self._excel_data is None:
            if not self.load_excel_data():
                return None

        data_list = []
        for idx, row in self._excel_data.iterrows():
            data_list.append({
                'index': int(idx),
                'clean_reason': str(row['clean_reason']).strip(),
                'category': str(row['Unnamed: 3']).strip()
            })

        return data_list

    def get_excel_category(self, clean_reason: str):
        """Get the actual category for a selected clean_reason.

        Args:
            clean_reason: The clean reason to look up.

        Returns:
            Optional[str]: Category string if found, None otherwise.
        """
        if self._excel_data is None:
            if not self.load_excel_data():
                return None

        matching_rows = self._excel_data[
            self._excel_data['clean_reason']
            .astype(str)
            .str.strip() == clean_reason
        ]

        if matching_rows.empty:
            return None

        row = matching_rows.iloc[0]
        return str(row['Unnamed: 3']).strip()

    def get_vlm_excel_data_list(self):
        """Get list of image options from VLM Excel file.

        Returns:
            Optional[List[Dict]]: List of dictionaries with index,
            image_path, image_filename, and groundtruth_fields.
            None if loading fails.
        """
        if self._vlm_excel_data is None:
            if not self.load_vlm_excel_data():
                return None

        image_col = self._vlm_excel_data.columns[0]
        groundtruth_cols = [
            col for col in self._vlm_excel_data.columns[1:]
        ]

        data_list = []
        for idx, row in self._vlm_excel_data.iterrows():
            image_filename = (
                str(row[image_col]).strip()
                if image_col else ''
            )

            if (image_filename and
                    image_filename.lower() not in [
                        'nan', 'none', ''
                    ]):
                image_path = f"images/{image_filename}"

                groundtruth_fields = {}
                for col in groundtruth_cols:
                    value = row[col]
                    if pd.isna(value):
                        value_str = ''
                    else:
                        value_str = str(value).strip()

                    if value_str and value_str.lower() != 'nan':
                        groundtruth_fields[str(col)] = value_str

                data_list.append({
                    'index': int(idx),
                    'image_path': image_path,
                    'image_filename': image_filename,
                    'groundtruth_fields': groundtruth_fields
                })

        return data_list


# Global instance for backward compatibility
_excel_loader = ExcelLoader()

# Backward compatibility functions
def load_excel_data():
    """Load Excel data - backward compatibility."""
    return _excel_loader.load_excel_data()


def load_vlm_excel_data():
    """Load VLM Excel data - backward compatibility."""
    return _excel_loader.load_vlm_excel_data()


def get_excel_data_list():
    """Get Excel data list - backward compatibility."""
    return _excel_loader.get_excel_data_list()


def get_excel_category(clean_reason: str):
    """Get Excel category - backward compatibility."""
    return _excel_loader.get_excel_category(clean_reason)


def get_vlm_excel_data_list():
    """Get VLM Excel data list - backward compatibility."""
    return _excel_loader.get_vlm_excel_data_list()
