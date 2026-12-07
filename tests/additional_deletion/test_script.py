from datetime import date
import os
import pandas as pd
import shutil
import subprocess
import unittest


def csv_to_list(csv_path):
    """Convert the contents of a CSV to a list which contains one list per row for easier comparison"""
    df = pd.read_csv(csv_path, dtype=str)
    csv_list = [df.columns.tolist()] + df.values.tolist()
    return csv_list


class MyTestCase(unittest.TestCase):

    def setUp(self):
        """Variables used in all the tests"""
        # NOTE: the created date needs to be updated to match the local copy of test data
        self.created = '2026-12-04'
        self.deleted = date.today().strftime('%Y-%m-%d')

    def tearDown(self):
        """Delete the script output"""
        log_path = os.path.join('test_data', 'script', 'file_deletion_log_addition.csv')
        if os.path.exists(log_path):
            os.remove(log_path)

    def test_css_arch(self):
        """Test for the css_archiving format. The files to delete are in subfolders."""
        # Runs the script.
        script_path = os.path.join('..', '..', 'additional_deletion.py')
        delete_directory = os.path.join('test_data', 'script', 'css_archiving', 'delete')
        input_directory = os.path.join('test_data', 'script', 'css_archiving', 'export')
        output_directory = os.path.join('test_data', 'script')
        subprocess.run(f"python {script_path} css_arch {delete_directory} {input_directory} {output_directory}", shell=True)

        # Verifies the contents of the log.
        result = csv_to_list(os.path.join('test_data', 'script', 'file_deletion_log_addition.csv'))
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['test_data\\script\\css_archiving\\delete\\1.txt', '0.5', self.created, self.deleted,
                     '601D828FBB57D834291B7FE2433F81F4', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\level2\\file2.txt', '0.5', self.created,
                     self.deleted, 'A3A5C812700D98C5CA36D8CDC6C8CC36', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\level2\\level3\\file3.txt', '1.1',
                     self.created, self.deleted, '62FB2773F71B7CA59D7AF224C3CF9105', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\ag.txt', '0.2', self.created,
                     self.deleted, 'BA3EE3A98364B8C26C42A2E61A6F77EC', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\A\\a1.txt', '0.2', self.created,
                     self.deleted, '0C20DFDA12E5E6F2B6B1C50CBBB4E8A2', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\A\\a2.txt', '8.4', self.created,
                     self.deleted, '76224F2F9007F02FB6D78CE43F7C2DCC', 'Additional deletion: ADD REASON']]
        self.assertEqual(expected, result, "Problem with test for css_arch")

    def test_css_diff(self):
        """Test for the css_dif format. There files to delete are not in subfolders."""
        # Runs the script.
        script_path = os.path.join('..', '..', 'additional_deletion.py')
        delete_directory = os.path.join('test_data', 'script', 'css_dif', 'delete')
        input_directory = os.path.join('test_data', 'script', 'css_dif', 'export')
        output_directory = os.path.join('test_data', 'script')
        subprocess.run(f"python {script_path} css_arch {delete_directory} {input_directory} {output_directory}", shell=True)

        # Verifies the contents of the log.
        result = csv_to_list(os.path.join('test_data', 'script', 'file_deletion_log_addition.csv'))
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['test_data\\script\\css_dif\\delete\\1.txt', '0.5', self.created, self.deleted,
                     '601D828FBB57D834291B7FE2433F81F4', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_dif\\delete\\a1.txt', '0.2', self.created, self.deleted,
                     '0C20DFDA12E5E6F2B6B1C50CBBB4E8A2', 'Additional deletion: ADD REASON'],
                    ['test_data\\script\\css_dif\\delete\\file3.txt', '1.1', self.created, self.deleted,
                     '62FB2773F71B7CA59D7AF224C3CF9105', 'Additional deletion: ADD REASON']]
        self.assertEqual(expected, result, "Problem with test for css_dif")


if __name__ == '__main__':
    unittest.main()
