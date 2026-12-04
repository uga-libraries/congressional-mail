import os
import unittest
from cms_data_interchange_format import qc_redacted_metadata
from test_script import csv_to_list


class MyTestCase(unittest.TestCase):

    def tearDown(self):
        """Delete the QC report, if made by the test"""
        for test_type in ['correct', 'column_errors', 'row_errors']:
            report = os.path.join('test_data', 'qc_redacted_metadata', test_type, 'redacted_metadata_qc.csv')
            if os.path.exists(report):
                os.remove(report)

    def test_correct(self):
        """Test for when the redacted metadata files are correct"""
        # Make variables and run the function being tested.
        year_dict = {'2021': 1, '2023': 3, 'undated': 2}
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'correct')
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '6', 'BLANK'],
                    ['2021', 'True', '1', '1', 'True'],
                    ['2023', 'True', '3', '3', 'True'],
                    ['undated', 'True', '2', '2', 'True']]
        self.assertEqual(expected, result, "Problem with test for correct")

    def test_column_errors(self):
        """Test for when the columns are wrong: 2021 has different names, 2023 is missing 2, and undated has 3 extra"""
        # Make variables and run the function being tested.
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'column_errors')
        year_dict = {'2021': 1, '2023': 3, 'undated': 2}
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '6', 'BLANK'],
                    ['2021', 'False', '1', '1', 'True'],
                    ['2023', 'False', '3', '3', 'True'],
                    ['undated', 'False', '2', '2', 'True']]
        self.assertEqual(expected, result, "Problem with test for column_errors")

    def test_row_errors(self):
        """Test for when the number of rows is wrong: 2021 has 1 too few, 2023 has 2 extra,
        2025 has no year csv, and undated is not in the dictionary"""
        # Make variables and run the function being tested.
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'row_errors')
        year_dict = {'2021': 2, '2023': 1, '2025': 7}
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '6', 'BLANK'],
                    ['2021', 'True', '2', '1', 'False'],
                    ['2023', 'True', '1', '3', 'False'],
                    ['undated', 'True', '0', '2', 'False'],
                    ['2025', 'No by year csv made', '7', '0', 'False']]
        self.assertEqual(expected, result, "Problem with test for row_errors")


if __name__ == '__main__':
    unittest.main()
