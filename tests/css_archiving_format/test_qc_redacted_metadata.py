import os
import unittest
from css_archiving_format import qc_redacted_metadata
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
        year_dict = {'2021': 1, '2023': 2, 'undated': 1}
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'correct')
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '4', 'BLANK'],
                    ['2021', 'True', '1', '1', 'True'],
                    ['2023', 'True', '2', '2', 'True'],
                    ['undated', 'True', '1', '1', 'True']]
        self.assertEqual(expected, result, "Problem with test for correct")

    def test_column_errors(self):
        """Test for when the columns are wrong: 2021 has different names, 2023 is missing 2, and undated has 3 extra"""
        # Make variables and run the function being tested.
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'column_errors')
        year_dict = {'2021': 1, '2023': 2, 'undated': 1}
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '4', 'BLANK'],
                    ['2021', 'False', '1', '1', 'True'],
                    ['2023', 'False', '2', '2', 'True'],
                    ['undated', 'False', '1', '1', 'True']]
        self.assertEqual(expected, result, "Problem with test for column_errors")

    def test_row_errors(self):
        """Test for when the number of rows is wrong: 2021 has 2 extra, 2023 has 1 too few,
        2025 has no year csv, and undated is not in the dictionary"""
        # Make variables and run the function being tested.
        output_dir = os.path.join('test_data', 'qc_redacted_metadata', 'row_errors')
        year_dict = {'2021': 3, '2023': 1, '2025': 10}
        qc_redacted_metadata(output_dir, year_dict)

        # Confirm the contents of redacted_metadata_qc.csv.
        result = csv_to_list(os.path.join(output_dir, 'redacted_metadata_qc.csv'))
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '4', 'BLANK'],
                    ['2021', 'True', '3', '1', 'False'],
                    ['2023', 'True', '1', '2', 'False'],
                    ['undated', 'True', '0', '1', 'False'],
                    ['2025', 'No by year csv made', '10', '0', 'False']]
        self.assertEqual(expected, result, "Problem with test for row_errors")


if __name__ == '__main__':
    unittest.main()
