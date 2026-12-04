from datetime import date
import os
import pandas as pd
import shutil
import subprocess
import unittest


def csv_to_list(csv_path, sort=False):
    """Convert the contents of a CSV to a list which contains one list per row for easier comparison
    with the option to sort for the report with inconsistent row order"""
    df = pd.read_csv(csv_path, dtype=str)
    df = df.fillna('BLANK')
    if sort:
        df = df.sort_values(by=['Category', 'Path'])
    csv_list = [df.columns.tolist()] + df.values.tolist()
    return csv_list


def files_in_dir(dir_path):
    """Make a list of every file in a directory, for testing the result of the function"""
    file_list = []
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_list.append(file)
    return file_list


def make_dir_list(dir_path):
    """Make a list of the folders and files in the directory to compare to expected results"""
    contents_list = []
    for root, dirs, files in os.walk(dir_path):
        for dir_name in dirs:
            contents_list.append(os.path.join(root, dir_name))
        for file_name in files:
            contents_list.append(os.path.join(root, file_name))
    return contents_list


class MyTestCase(unittest.TestCase):

    def tearDown(self):
        """Remove script outputs and copies of test data, if they were made"""
        # These same folder name is used for the copied input, regardless of mode, to simplify deletion.
        folder_path = os.path.join('test_data', 'script', 'output_dir')
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)

    def test_correct_access(self):
        """Test for when the script runs correctly and is in access mode."""
        # Makes a copy of the test data in the repo, to simplify deleting script outputs.
        output_directory = os.path.join(os.getcwd(), 'test_data', 'script', 'output_dir')
        shutil.copytree(os.path.join('test_data', 'script', 'Access'), output_directory)

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join(output_directory, 'constituent_mail_export')
        printed = subprocess.run(f"python {script_path} {input_directory} access",
                                 shell=True, capture_output=True, text=True)

        # Tests the printed statement.
        result = printed.stdout
        expected = ("\nThe script is running in access mode.\n"
                    "It will remove rows for deleted or restricted letters and columns with PII, "
                    "make copies of the metadata split by calendar year, "
                    "make a copy of the letters to and from constituents organized by topic,"
                    "and make the inventory for the finding aid.\n"
                    "\nFor QC"
                    "\nRows removed for appraisal: 2"
                    "\nRows removed for restriction: 3\n"
                    "Starting topic A, which has 6 unique document paths in the df\n"
                    "Starting topic A1, which has 6 unique document paths in the df\n"
                    "Starting topic B, which has 2 unique document paths in the df\n"
                    "Starting topic B1, which has 4 unique document paths in the df\n"
                    "Starting topic B2, which has 2 unique document paths in the df\n"
                    "\nDeleting empty folders at all levels\n")
        self.assertEqual(expected, result, "Problem with test for access, printed statement")

        # Tests the contents of archiving_correspondence_redacted.csv.
        csv_path = os.path.join(output_directory, 'archiving_correspondence_redacted.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'out_id', 'out_type', 'out_method', 'out_date',
                     'out_topic', 'out_document_name'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     'r100', 'General', 'Email', '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt'],
                    ['F city', 'FL', '10234', 'BLANK', 'f600', 'General', 'Email', '20230202', 'B1',
                     '..\\documents\\BlobExport\\objects\\xxxxxx.txt', 'r600', 'General', 'Email', '20230212',
                     'B', '..\\documents\\BlobExport\\indivletters\\00000Z.txt']]
        self.assertEqual(expected, result, "Problem with test for access, archiving_correspondence_redacted.csv")

        # Tests the contents of 2021.csv.
        csv_path = os.path.join(output_directory, 'correspondence_metadata_by_year', '2021.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_document_name'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     'r100', 'General', 'Email', '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt']]
        self.assertEqual(expected, result, "Problem with test for access, 2021.csv")

        # Tests the contents of 2023.csv.
        csv_path = os.path.join(output_directory, 'correspondence_metadata_by_year', '2023.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_document_name'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt'],
                    ['F city', 'FL', '10234', 'BLANK', 'f600', 'General', 'Email', '20230202', 'B1',
                     '..\\documents\\BlobExport\\objects\\xxxxxx.txt', 'r600', 'General', 'Email', '20230212',
                     'B', '..\\documents\\BlobExport\\indivletters\\00000Z.txt']]
        self.assertEqual(expected, result, "Problem with test for access, 2023.csv")

        # Tests the contents of 2024.csv.
        csv_path = os.path.join(output_directory, 'correspondence_metadata_by_year', '2024.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_document_name'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt']]
        self.assertEqual(expected, result, "Problem with test for access, 2024.csv")

        # Tests that no undated.csv was made.
        result = os.path.exists(os.path.join(output_directory, 'correspondence_metadata_by_year', 'undated.csv'))
        self.assertEqual(False, result, "Problem with test for access, undated.csv")

        # Tests the contents of redacted_metadata_qc.csv.
        csv_path = os.path.join(output_directory, 'redacted_metadata_qc.csv')
        result = csv_to_list(csv_path)
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '4', 'BLANK'],
                    ['2021', 'True', '1', '1', 'True'],
                    ['2023', 'True', '2', '2', 'True'],
                    ['2024', 'True', '1', '1', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, redacted_metadata_qc.csv")

        # Tests that correspondence_by_topic has the expected files.
        by_topic = os.path.join(output_directory, 'correspondence_by_topic')
        result = make_dir_list(by_topic)
        expected = [os.path.join(by_topic, 'A'),
                    os.path.join(by_topic, 'A1'),
                    os.path.join(by_topic, 'B1'),
                    os.path.join(by_topic, 'B2'),
                    os.path.join(by_topic, 'A', 'formletters'),
                    os.path.join(by_topic, 'A', 'indivletters'),
                    os.path.join(by_topic, 'A', 'objects'),
                    os.path.join(by_topic, 'A', 'A_metadata.csv'),
                    os.path.join(by_topic, 'A', 'formletters', 'A.txt'),
                    os.path.join(by_topic, 'A', 'indivletters', '000001.txt'),
                    os.path.join(by_topic, 'A', 'indivletters', '000003.txt'),
                    os.path.join(by_topic, 'A', 'objects', '111111.txt'),
                    os.path.join(by_topic, 'A', 'objects', '111111_add.txt'),
                    os.path.join(by_topic, 'A', 'objects', '333333.txt'),
                    os.path.join(by_topic, 'A1', 'formletters'),
                    os.path.join(by_topic, 'A1', 'indivletters'),
                    os.path.join(by_topic, 'A1', 'objects'),
                    os.path.join(by_topic, 'A1', 'A1_metadata.csv'),
                    os.path.join(by_topic, 'A1', 'formletters', 'A.txt'),
                    os.path.join(by_topic, 'A1', 'indivletters', '000001.txt'),
                    os.path.join(by_topic, 'A1', 'indivletters', '000003.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '111111.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '111111_add.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '333333.txt'),
                    os.path.join(by_topic, 'B1', 'indivletters'),
                    os.path.join(by_topic, 'B1', 'objects'),
                    os.path.join(by_topic, 'B1', 'B1_metadata.csv'),
                    os.path.join(by_topic, 'B1', 'indivletters', '000002.txt'),
                    os.path.join(by_topic, 'B1', 'objects', '222222.txt'),
                    os.path.join(by_topic, 'B2', 'indivletters'),
                    os.path.join(by_topic, 'B2', 'objects'),
                    os.path.join(by_topic, 'B2', 'B2_metadata.csv'),
                    os.path.join(by_topic, 'B2', 'indivletters', '000002.txt'),
                    os.path.join(by_topic, 'B2', 'objects', '222222.txt')]
        self.assertEqual(expected, result, "Problem with test for access, Correspondence_by_Topic")

        # Tests the contents of topics_sort_file_move_errors.csv
        csv_path = os.path.join(output_directory, 'topics_sort_file_move_errors.csv')
        result = csv_to_list(csv_path)
        expected = [['B', '..\\documents\\BlobExport\\objects\\xxxxxx.txt'],
                    ['B', '..\\documents\\BlobExport\\indivletters\\00000Z.txt'],
                    ['B1', '..\\documents\\BlobExport\\objects\\xxxxxx.txt'],
                    ['B1', '..\\documents\\BlobExport\\indivletters\\00000Z.txt']]
        self.assertEqual(expected, result, "Problem with test for access, topics_sort_file_move_errors.csv")

        # Tests the contents of A_metadata.csv
        csv_path = os.path.join(by_topic, 'A', 'A_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_split', 'in_document_name_present',
                     'out_id', 'out_type', 'out_method', 'out_date', 'out_topic', 'out_document_name',
                     'out_document_name_split', 'out_document_name_present'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111.txt', 'True', 'r100', 'General', 'Email', '20210111',
                     'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111_add.txt', 'True', 'r100', 'General', 'Email',
                     '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313',
                     'A', '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\formletters\\A.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, A_metadata.csv")

        # Tests the contents of A1_metadata.csv
        csv_path = os.path.join(by_topic, 'A1', 'A1_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_split', 'in_document_name_present', 'out_id',
                     'out_type', 'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_split',
                     'out_document_name_present'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111.txt', 'True', 'r100', 'General', 'Email', '20210111',
                     'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111_add.txt', 'True', 'r100', 'General', 'Email',
                     '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\formletters\\A.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, A1_metadata.csv")

        # Tests the contents of B1_metadata.csv
        csv_path = os.path.join(by_topic, 'B1', 'B1_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_present', 'out_id', 'out_type',
                     'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_present'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'True', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, B1_metadata.csv")

        # Tests the contents of B2_metadata.csv
        csv_path = os.path.join(by_topic, 'B2', 'B2_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_present', 'out_id', 'out_type',
                     'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_present'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'True', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, B2_metadata.csv")

        # Tests the contents of finding_aid_inventory.csv
        csv_path = os.path.join(output_directory, 'finding_aid_inventory.csv')
        result = csv_to_list(csv_path)
        expected = [['title', 'hierarchical relationship', 'description level', 'publish', 'restrictions apply',
                     'date begin', 'date end', 'date type', 'date expression', 'extent portion', 'extent number',
                     'extent type', 'container instance type', 'top container type', 'top container', 'barcode'],
                    ['Constituent Mail Export [electronic files]', '1', 'series', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['Correspondence by Topic [electronic files]', '2', 'file', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['A [electronic files]', '3', 'file', 'True', 'BLANK', '2021', '2024', 'inclusive', '2021-2024',
                     'Whole', '2e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000001', 'collid-access-000001'],
                    ['A1 [electronic files]', '3', 'file', 'True', 'BLANK', '2021', '2024', 'inclusive', '2021-2024',
                     'Whole', '2e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000002', 'collid-access-000002'],
                    ['B1 [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000003', 'collid-access-000003'],
                    ['B2 [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000004', 'collid-access-000004'],
                    ['Correspondence Metadata [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD', 'TBD',
                     'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000005', 'collid-access-000005'],
                    ['Form Letters [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD', 'TBD', 'TBD',
                     'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000006', 'collid-access-000006'],
                    ['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD', 'TBD', 'TBD',
                     'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records', 'TBD', 'TBD']]
        self.assertEqual(expected, result, "Problem with test for access, finding_aid_inventory.csv")

    def test_correct_access_restart(self):
        """Test for when the script runs correctly and is in access_restart mode"""
        # Makes a copy of the test data in the repo, to simplify deleting script outputs.
        output_directory = os.path.join(os.getcwd(), 'test_data', 'script', 'output_dir')
        shutil.copytree(os.path.join('test_data', 'script', 'access_restart'), output_directory)

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join(output_directory, 'constituent_mail_export')
        printed = subprocess.run(f"python {script_path} {input_directory} access_restart",
                                 shell=True, capture_output=True, text=True)

        # Tests the printed statement.
        result = printed.stdout
        expected = ("\nThe script is running in access_restart mode.\n"
                    "It will continue copying the letters to and from constituents organized by topic, "
                    "skipping topics already done prior to the script being stopped,"
                    "and make the inventory for the finding aid.\n"
                    "Starting topic A1, which has 6 unique document paths in the df\n"
                    "Starting topic B, which has 2 unique document paths in the df\n"
                    "Starting topic B1, which has 4 unique document paths in the df\n"
                    "Starting topic B2, which has 2 unique document paths in the df\n"
                    "\nDeleting empty folders at all levels\n")
        self.assertEqual(expected, result, "Problem with test for access_restart, printed statement")

        # Tests that correspondence_by_topic has the expected files.
        by_topic = os.path.join(output_directory, 'correspondence_by_topic')
        result = make_dir_list(by_topic)
        expected = [os.path.join(by_topic, 'A'),
                    os.path.join(by_topic, 'A1'),
                    os.path.join(by_topic, 'B1'),
                    os.path.join(by_topic, 'B2'),
                    os.path.join(by_topic, 'A', 'formletters'),
                    os.path.join(by_topic, 'A', 'indivletters'),
                    os.path.join(by_topic, 'A', 'objects'),
                    os.path.join(by_topic, 'A', 'A_metadata.csv'),
                    os.path.join(by_topic, 'A', 'formletters', 'A.txt'),
                    os.path.join(by_topic, 'A', 'indivletters', '000001.txt'),
                    os.path.join(by_topic, 'A', 'indivletters', '000003.txt'),
                    os.path.join(by_topic, 'A', 'objects', '111111.txt'),
                    os.path.join(by_topic, 'A', 'objects', '111111_add.txt'),
                    os.path.join(by_topic, 'A', 'objects', '333333.txt'),
                    os.path.join(by_topic, 'A1', 'formletters'),
                    os.path.join(by_topic, 'A1', 'indivletters'),
                    os.path.join(by_topic, 'A1', 'objects'),
                    os.path.join(by_topic, 'A1', 'A1_metadata.csv'),
                    os.path.join(by_topic, 'A1', 'formletters', 'A.txt'),
                    os.path.join(by_topic, 'A1', 'indivletters', '000001.txt'),
                    os.path.join(by_topic, 'A1', 'indivletters', '000003.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '111111.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '111111_add.txt'),
                    os.path.join(by_topic, 'A1', 'objects', '333333.txt'),
                    os.path.join(by_topic, 'B1', 'indivletters'),
                    os.path.join(by_topic, 'B1', 'objects'),
                    os.path.join(by_topic, 'B1', 'B1_metadata.csv'),
                    os.path.join(by_topic, 'B1', 'indivletters', '000002.txt'),
                    os.path.join(by_topic, 'B1', 'objects', '222222.txt'),
                    os.path.join(by_topic, 'B2', 'indivletters'),
                    os.path.join(by_topic, 'B2', 'objects'),
                    os.path.join(by_topic, 'B2', 'B2_metadata.csv'),
                    os.path.join(by_topic, 'B2', 'indivletters', '000002.txt'),
                    os.path.join(by_topic, 'B2', 'objects', '222222.txt')]
        self.assertEqual(expected, result, "Problem with test for access_restart, Correspondence_by_Topic")

        # Tests the contents of topics_sort_file_move_errors.csv
        csv_path = os.path.join(output_directory, 'topics_sort_file_move_errors.csv')
        result = csv_to_list(csv_path)
        expected = [['B', '..\\documents\\BlobExport\\objects\\xxxxxx.txt'],
                    ['B', '..\\documents\\BlobExport\\indivletters\\00000Z.txt'],
                    ['B1', '..\\documents\\BlobExport\\objects\\xxxxxx.txt'],
                    ['B1', '..\\documents\\BlobExport\\indivletters\\00000Z.txt']]
        self.assertEqual(expected, result, "Problem with test for access_restart, topics_sort_file_move_errors.csv")

        # Tests the contents of A_metadata.csv
        csv_path = os.path.join(by_topic, 'A', 'A_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_split', 'in_document_name_present',
                     'out_id', 'out_type', 'out_method', 'out_date', 'out_topic', 'out_document_name',
                     'out_document_name_split', 'out_document_name_present'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111.txt', 'True', 'r100', 'General', 'Email', '20210111',
                     'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111_add.txt', 'True', 'r100', 'General', 'Email',
                     '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313',
                     'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\formletters\\A.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access_restart, A_metadata.csv")

        # Tests the contents of A1_metadata.csv
        csv_path = os.path.join(by_topic, 'A1', 'A1_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_split', 'in_document_name_present', 'out_id',
                     'out_type', 'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_split',
                     'out_document_name_present'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111.txt', 'True', 'r100', 'General', 'Email', '20210111',
                     'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'A1',
                     '..\\documents\\BlobExport\\objects\\111111.txt^..\\documents\\BlobExport\\objects\\111111_add.txt',
                     '..\\documents\\BlobExport\\objects\\111111_add.txt', 'True', 'r100', 'General', 'Email',
                     '20210111', 'A', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\formletters\\A.txt', 'True'],
                    ['C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'A1',
                     '..\\documents\\BlobExport\\objects\\333333.txt', '..\\documents\\BlobExport\\objects\\333333.txt',
                     'True', 'r300', 'General', 'Email', '20240313', 'A',
                     '..\\documents\\BlobExport\\formletters\\A.txt^..\\documents\\BlobExport\\indivletters\\000003.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access_restart, A1_metadata.csv")

        # Tests the contents of B1_metadata.csv
        csv_path = os.path.join(by_topic, 'B1', 'B1_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_present', 'out_id', 'out_type',
                     'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_present'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'True', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access_restart, B1_metadata.csv")

        # Tests the contents of B2_metadata.csv
        csv_path = os.path.join(by_topic, 'B2', 'B2_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_document_name', 'in_document_name_present', 'out_id', 'out_type',
                     'out_method', 'out_date', 'out_topic', 'out_document_name', 'out_document_name_present'],
                    ['B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     '..\\documents\\BlobExport\\objects\\222222.txt', 'True', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', '..\\documents\\BlobExport\\indivletters\\000002.txt', 'True']]
        self.assertEqual(expected, result, "Problem with test for access_restart, B2_metadata.csv")

        # Tests the contents of finding_aid_inventory.csv
        csv_path = os.path.join(output_directory, 'finding_aid_inventory.csv')
        result = csv_to_list(csv_path)
        expected = [['title', 'hierarchical relationship', 'description level', 'publish', 'restrictions apply',
                     'date begin', 'date end', 'date type', 'date expression', 'extent portion', 'extent number',
                     'extent type', 'container instance type', 'top container type', 'top container', 'barcode'],
                    ['Constituent Mail Export [electronic files]', '1', 'series', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['Correspondence by Topic [electronic files]', '2', 'file', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['A [electronic files]', '3', 'file', 'True', 'BLANK', '2021', '2024', 'inclusive', '2021-2024',
                     'Whole', '2e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000001', 'collid-access-000001'],
                    ['A1 [electronic files]', '3', 'file', 'True', 'BLANK', '2021', '2024', 'inclusive', '2021-2024',
                     'Whole', '2e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000002', 'collid-access-000002'],
                    ['B1 [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000003', 'collid-access-000003'],
                    ['B2 [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000004', 'collid-access-000004'],
                    ['Correspondence Metadata [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD', 'TBD',
                     'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000005', 'collid-access-000005'],
                    ['Form Letters [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD', 'TBD', 'TBD',
                     'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000006', 'collid-access-000006'],
                    ['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD', 'TBD', 'TBD',
                     'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records', 'TBD', 'TBD']]
        self.assertEqual(expected, result, "Problem with test for access, finding_aid_inventory.csv")

    def test_correct_accession(self):
        """Test for when the script runs correctly and is in accession mode."""
        # Makes a copy of the test data in the repo, to simplify deleting script outputs.
        shutil.copytree(os.path.join('test_data', 'script', 'Accession'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        printed = subprocess.run(f"python {script_path} {input_directory} accession",
                                 shell=True, capture_output=True, text=True)

        # Tests the printed statement.
        result = printed.stdout
        expected = ("\nThe script is running in accession mode.\n"
                    "It will produce usability reports and not change the export.\n")
        self.assertEqual(expected, result, "Problem with test for accession, printed statement")

        # Tests the contents of metadata_formatting_errors_state.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'metadata_formatting_errors_state.csv')
        result = csv_to_list(csv_path)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Ms.', 'Diane', 'D.', 'Dudly', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '456 D St', 'BLANK', 'BLANK', 
                     'BLANK', 'D city', 'DEL', '45678', 'BLANK', 'd100', 'General', 'Email', '20210101', 'Casework', 
                     'BLANK', '..\\documents\\BlobExport\\objects\\444444.txt', 'BLANK', 'r400', 'General', 'Email', 
                     '20210111', 'Recommendations', 'BLANK', '..\\documents\\BlobExport\\formletters\\D.txt', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\444444.txt', '..\\documents\\BlobExport\\formletters\\D.txt'],
                    ['Ms.', 'Fiona', 'F.', 'Fowler', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'fl', '67890', 'BLANK', 'f100', 'General', 'Email', '20210101',
                     'Social Security^Casework', 'BLANK', 'BLANK', 'BLANK', 'r600', 'General', 'Email', '20210111', 
                     'E', 'BLANK', '..\\documents\\BlobExport\\formletters\\F.txt', 'BLANK', 'BLANK',
                     '..\\documents\\BlobExport\\formletters\\F.txt']]
        self.assertEqual(expected, result, "Problem with test for accession, metadata_formatting_errors_state.csv")

        # Tests the contents of metadata_formatting_errors_out_date.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'metadata_formatting_errors_out_date.csv')
        result = csv_to_list(csv_path)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Mr.', 'Clive', 'C.', 'Cooper', 'Jr.', 'BLANK', 'CEO', 'Company', 'Attn: C', 'Division', 'POBox',
                     '345 C St', 'C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'Misc',
                     'Maybe case work', '..\\documents\\BlobExport\\objects\\333333.txt', 'BLANK', 'r300', 'General',
                     'Email', '2024-03-13', 'B1^B2', 'BLANK', '..\\documents\\BlobExport\\indivletters\\000003.txt', 
                     'BLANK', '..\\documents\\BlobExport\\objects\\333333.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt']]
        self.assertEqual(expected, result, "Problem with test for accession, metadata_formatting_errors_out_date.csv")

        # Tests the other metadata formatting reports were not made.
        output_directory = os.path.join('test_data', 'script', 'output_dir')
        result = [os.path.exists(os.path.join(output_directory, 'metadata_formatting_errors_zip.csv')),
                  os.path.exists(os.path.join(output_directory, 'metadata_formatting_errors_in_date.csv')),
                  os.path.exists(os.path.join(output_directory, 'metadata_formatting_errors_in_doc.csv')),
                  os.path.exists(os.path.join(output_directory, 'metadata_formatting_errors_out_doc.csv'))]
        expected = [False, False, False, False]
        self.assertEqual(expected, result, "Problem with test for accession, other metadata formatting reports")

        # Tests the contents of topics_report.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_report.csv')
        result = csv_to_list(csv_path)
        expected = [['Topic', 'In_Topic_Count', 'Out_Topic_Count', 'Total'],
                    ['B1^B2', '1', '2', '3'],
                    ['BLANK', '0', '2', '2'],
                    ['Casework', '1', '0', '1'],
                    ['E', '1', '2', '3'],
                    ['Misc', '2', '0', '2'],
                    ['Recommendations', '1', '1', '2'],
                    ['Social Security^Casework', '1', '0', '1']]
        self.assertEqual(expected, result, "Problem with test for accession, topics_report.csv")

        # Tests the contents of usability_report_matching.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_matching.csv')
        result = csv_to_list(csv_path)
        expected = [['Category', 'Row/File_Count', 'Row_Percent'],
                    ['Match', '10', '71%'],
                    ['Metadata_Only', '3', '21%'],
                    ['Metadata_Blank', '1', '7%'],
                    ['Directory_Only', '2', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_matching.csv")

        # Tests the contents of usability_report_matching_details.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_matching_details.csv')
        result = csv_to_list(csv_path, sort=True)
        expected = [['Category', 'Path'],
                    ['Directory Only', 'test_data\\script\\output_dir\\constituent_mail_export\\documents\\formletters\\b.txt'],
                    ['Directory Only', 'test_data\\script\\output_dir\\constituent_mail_export\\documents\\objects\\666666.txt'],
                    ['Metadata Only', 'test_data\\script\\output_dir\\constituent_mail_export\\documents\\objects\\444444.txt'],
                    ['Metadata Only', 'test_data\\script\\output_dir\\constituent_mail_export\\documents\\objects\\555555.txt'],
                    ['Metadata Only', 'test_data\\script\\output_dir\\constituent_mail_export\\documents\\objects\\b.txt']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_matching_details.csv")

        # Tests the contents of usability_report_metadata.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['Column_Name', 'Present', 'Blank_Count', 'Blank_Percent', 'Formatting_Errors'],
                    ['prefix', 'True', '0', '0.0', 'uncheckable'],
                    ['first', 'True', '0', '0.0', 'uncheckable'],
                    ['middle', 'True', '0', '0.0', 'uncheckable'],
                    ['last', 'True', '0', '0.0', 'uncheckable'],
                    ['suffix', 'True', '6', '85.71', 'uncheckable'],
                    ['appellation', 'True', '6', '85.71', 'uncheckable'],
                    ['title', 'True', '6', '85.71', 'uncheckable'],
                    ['org', 'True', '6', '85.71', 'uncheckable'],
                    ['addr1', 'True', '0', '0.0', 'uncheckable'],
                    ['addr2', 'True', '5', '71.43', 'uncheckable'],
                    ['addr3', 'True', '6', '85.71', 'uncheckable'],
                    ['addr4', 'True', '6', '85.71', 'uncheckable'],
                    ['city', 'True', '0', '0.0', 'uncheckable'],
                    ['state', 'True', '0', '0.0', '2'],
                    ['zip', 'True', '0', '0.0', '0'],
                    ['country', 'True', '7', '100.0', 'uncheckable'],
                    ['in_id', 'True', '0', '0.0', 'uncheckable'],
                    ['in_type', 'True', '0', '0.0', 'uncheckable'],
                    ['in_method', 'True', '0', '0.0', 'uncheckable'],
                    ['in_date', 'True', '0', '0.0', '0'],
                    ['in_topic', 'True', '0', '0.0', 'uncheckable'],
                    ['in_text', 'True', '4', '57.14', 'uncheckable'],
                    ['in_document_name', 'True', '1', '14.29', 'see in_document_name_split'],
                    ['in_fillin', 'True', '7', '100.0', 'uncheckable'],
                    ['out_id', 'True', '0', '0.0', 'uncheckable'],
                    ['out_type', 'True', '0', '0.0', 'uncheckable'],
                    ['out_method', 'True', '0', '0.0', 'uncheckable'],
                    ['out_date', 'True', '0', '0.0', '1'],
                    ['out_topic', 'True', '2', '28.57', 'uncheckable'],
                    ['out_text', 'True', '7', '100.0', 'uncheckable'],
                    ['out_document_name', 'True', '0', '0.0', 'see out_document_name_split'],
                    ['out_fillin', 'True', '6', '85.71', 'uncheckable'],
                    ['in_document_name_split', 'True', '1', '14.29', '0'],
                    ['out_document_name_split', 'True', '0', '0.0', '0']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_metadata.csv")

    def test_correct_appraisal_delete(self):
        """Test for when the script runs correctly and is in appraisal_delete mode."""
        # Makes a copy of the test data in the repo, since the script alters the data.
        shutil.copytree(os.path.join('test_data', 'script', 'Appraisal_Delete'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        printed = subprocess.run(f"python {script_path} {input_directory} appraisal_delete",
                                 shell=True, capture_output=True, text=True)

        # Tests the printed statement.
        result = printed.stdout
        expected = ("\nThe script is running in appraisal_delete mode.\n"
                    "It will delete letters due to appraisal but not change the metadata.\n")
        self.assertEqual(expected, result, "Problem with test for appraisal_delete, printed statement")

        # Tests the contents of the file deletion log.
        today = date.today().strftime('%Y-%m-%d')
        csv_path = os.path.join('test_data', 'script', 'output_dir', f"file_deletion_log_{today}.csv")
        result = csv_to_list(csv_path)
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['..\\documents\\objects\\333333.txt'.replace('..', input_directory),
                     '0.8', today, today, '09F83C9A1604F2DBCB8471DACCB99A49', 'Casework'],
                    ['..\\documents\\indivletters\\000003.txt'.replace('..', input_directory),
                     '3.5', today, today, '3E273CCDD4D24DBFCD55B519999BABC7', 'Casework'],
                    ['..\\documents\\objects\\111111.txt'.replace('..', input_directory),
                     '0.0', today, today, 'C53D3BB354B533DE159BB7C89E0433D5', 'Academy_Application'],
                    ['..\\documents\\indivletters\\000001.txt'.replace('..', input_directory),
                     '0.1', today, today, '21E65C7B733959A8B3E6071EB0748BF6', 'Academy_Application'],
                    ['..\\documents\\objects\\444444.txt'.replace('..', input_directory),
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'Cannot delete: FileNotFoundError'],
                    ['..\\documents\\objects\\555555.txt'.replace('..', input_directory),
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'Cannot delete: FileNotFoundError'],
                    ['..\\documents\\indivletters\\000005.txt'.replace('..', input_directory),
                     '1.2', today, today, 'EFBB58E35027F2382E2C58F22B895B7C', 'Recommendation'],
                    ['..\\documents\\objects\\100000.txt'.replace('..', input_directory),
                     '0.0', today, today, 'C8C6E6C6592E2BFE70CDFA4257730BE5', 'Routine_Office'],
                    ['..\\documents\\objects\\200000.txt'.replace('..', input_directory),
                    '0.1', today, today, '04F481CBD40B72FF94AFDC987B454602', 'Routine_Office']]
        self.assertEqual(expected, result, "Problem with test for appraisal_delete, file deletion log")

        # Tests the contents of the input_directory, that all files that should be deleted are gone.
        result = files_in_dir(input_directory)
        expected = ['archiving_correspondence.dat', 'B.txt', 'D.txt', 'F.txt', '000007.txt',
                    '222222.txt', '666666.txt', '777777.txt']
        self.assertEqual(expected, result, "Problem with test for appraisal_delete, input_directory contents")

    def test_correct_appraisal_review(self):
        """Test for when the script runs correctly and is in appraisal_review mode."""
        # Makes a copy of the test data in the repo, since the script alters the data.
        shutil.copytree(os.path.join('test_data', 'script', 'Appraisal_Review'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        printed = subprocess.run(f"python {script_path} {input_directory} appraisal_review",
                                 shell=True, capture_output=True, text=True)

        # Tests the printed statement.
        result = printed.stdout
        expected = ("\nThe script is running in appraisal_review mode.\n"
                    "It will produce report to review for appraisal and restriction decisions and not change the export.\n")
        self.assertEqual(expected, result, "Problem with test for appraisal_review, printed statement")

        # Tests the contents of the appraisal check log.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'appraisal_check_log.csv')
        result = csv_to_list(csv_path)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split', 'Appraisal_Category'],
                    ['Ms.', 'Gretel', 'G.', 'Green', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '789 G St', 'BLANK',
                     'BLANK', 'BLANK', 'G city', 'GA', '78901', 'BLANK', 'g100', 'General', 'Email', '20210101',
                     'E', 'BLANK', '..\\documents\\BlobExport\\objects\\777777.txt', 'BLANK', 'r700', 'General',
                     'Email', '20210111', 'BLANK', 'BLANK', '..\\documents\\BlobExport\\indivletters\\000007.txt',
                     'Court case', '..\\documents\\BlobExport\\objects\\777777.txt',
                     '..\\documents\\BlobExport\\indivletters\\000007.txt', 'Casework']]
        self.assertEqual(expected, result, "Problem with test for appraisal_review, appraisal check log")

        # Tests the contents of the appraisal delete log.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'appraisal_delete_log.csv')
        result = csv_to_list(csv_path)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split', 'Appraisal_Category'],
                    ['Mr.', 'Clive', 'C.', 'Cooper', 'Jr.', 'BLANK', 'CEO', 'Company', 'Attn: C', 'Division', 'POBox',
                     '345 C St', 'C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Letter', '20240303', 'Misc',
                     'Maybe case work', '..\\documents\\BlobExport\\objects\\333333.txt', 'BLANK', 'r300', 'General',
                     'Email', '2024-03-13', 'B1^B2', 'BLANK', '..\\documents\\BlobExport\\indivletters\\000003.txt',
                     'BLANK', '..\\documents\\BlobExport\\objects\\333333.txt',
                     '..\\documents\\BlobExport\\indivletters\\000003.txt', 'Casework'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\BlobExport\\objects\\111111.txt', 'BLANK', 'r100', 'General',
                     'Email', '20210111', 'BLANK', 'BLANK', '..\\documents\\BlobExport\\indivletters\\000001.txt',
                     'BLANK', '..\\documents\\BlobExport\\objects\\111111.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'Academy_Application'],
                    ['Ms.', 'Diane', 'D.', 'Dudly', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '456 D St', 'BLANK', 'BLANK',
                     'BLANK', 'D city', 'DEL', '45678', 'BLANK', 'd100', 'General', 'Email', '20210101', 'Casework',
                     'BLANK', '..\\documents\\BlobExport\\objects\\444444.txt', 'BLANK', 'r400', 'General', 'Email',
                     '20210111', 'Recommendations', 'BLANK', '..\\documents\\BlobExport\\formletters\\D.txt', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\444444.txt', '..\\documents\\BlobExport\\formletters\\D.txt',
                     'Casework|Recommendation'],
                    ['Ms.', 'Emma', 'E.', 'Evans', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '567 E St', 'BLANK', 'BLANK',
                     'BLANK', 'E city', 'ME', '56789', 'BLANK', 'e100', 'General', 'Email', '20210101',
                     'Recommendations', 'BLANK', '..\\documents\\BlobExport\\objects\\555555.txt', 'BLANK', 'r500',
                     'General', 'Email', '20210111', 'E', 'BLANK',
                     '..\\documents\\BlobExport\\indivletters\\000005.txt',
                     'BLANK', '..\\documents\\BlobExport\\objects\\555555.txt',
                     '..\\documents\\BlobExport\\indivletters\\000005.txt', 'Recommendation'],
                    ['Ms.', 'Fiona', 'F.', 'Fowler', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'fl', '67890', 'BLANK', 'f100', 'General', 'Email', '20210101',
                     'Social Security^Casework', 'BLANK', 'BLANK', 'BLANK', 'r600', 'General', 'Email', '20210111',
                     'E', 'BLANK', '..\\documents\\BlobExport\\formletters\\F.txt', 'BLANK', 'BLANK',
                     '..\\documents\\BlobExport\\formletters\\F.txt', 'Casework'],
                    ['Mx.', 'Kyle', 'K.', 'Kris', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '444 K St', 'BLANK',
                     'BLANK', 'BLANK', 'K city', 'GA', '44444', 'BLANK', 'k100', 'General', 'Email', '20210101',
                     'Flag Request', 'note', '..\\documents\\BlobExport\\objects\\100000.txt', 'fill', 'r111',
                     'General', 'Email', '20210111', 'Flag Request', 'BLANK', 'BLANK', 'fill',
                     '..\\documents\\BlobExport\\objects\\100000.txt', 'BLANK', 'Routine_Office'],
                    ['Mx.', 'Lyla', 'L.', 'Lemon', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '555 L St', 'BLANK',
                     'BLANK', 'BLANK', 'L city', 'GA', '55555', 'BLANK', 'l100', 'General', 'Email', '20210101',
                     'congrats^scouts', 'note', '..\\documents\\BlobExport\\objects\\200000.txt', 'fill', 'r112',
                     'General', 'Email', '20210111', 'congrats^scouts', 'BLANK', 'BLANK', 'fill',
                     '..\\documents\\BlobExport\\objects\\200000.txt', 'BLANK', 'Routine_Office']]
        self.assertEqual(expected, result, "Problem with test for appraisal_review, appraisal delete log")

        # Tests the contents of restriction_review.csv
        result = csv_to_list(os.path.join('test_data', 'script', 'output_dir', 'restriction_review.csv'))
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1',
                     'addr2', 'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method',
                     'in_date', 'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type',
                     'out_method', 'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split', 'in_topic_split', 'out_topic_split'],
                    ['Ms.', 'Fiona', 'F.', 'Fowler', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'fl', '67890', 'BLANK', 'f100', 'General', 'Email', '20210101',
                     'Social Security^Casework', 'BLANK', 'BLANK', 'BLANK', 'r600', 'General', 'Email', '20210111',
                     'E', 'BLANK', '..\\documents\\BlobExport\\formletters\\F.txt', 'BLANK', 'BLANK',
                     '..\\documents\\BlobExport\\formletters\\F.txt', 'Social Security', 'E'],
                    ['Mx.', 'Harry', 'H.', 'Hills', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '111 H St', 'BLANK',
                     'BLANK', 'BLANK', 'H city', 'HI', '11111', 'BLANK', 'h100', 'General', 'Email', '20210101',
                     'refugee', 'note', '..\\documents\\BlobExport\\objects\\888888.txt', 'fill', 'r800', 'General',
                     'Email', '20210111', 'BLANK', 'note', '..\\documents\\BlobExport\\formletters\\H.txt', 'fill',
                     '..\\documents\\BlobExport\\objects\\888888.txt', '..\\documents\\BlobExport\\formletters\\H.txt',
                     'refugee', 'BLANK'],
                    ['Mx.', 'Ionia', 'I.', 'Invern', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '222 I St', 'BLANK',
                     'BLANK', 'BLANK', 'I city', 'IA', '22222', 'BLANK', 'i100', 'General', 'Email', '20210101',
                     'Admin', 'note', '..\\documents\\BlobExport\\objects\\999999.txt', 'fill', 'r900', 'General',
                     'Email', '20210111', 'citizenship', 'note', '..\\documents\\BlobExport\\formletters\\I.txt',
                     'fill', '..\\documents\\BlobExport\\objects\\999999.txt',
                     '..\\documents\\BlobExport\\formletters\\I.txt','Admin', 'citizenship'],
                    ['Mx.', 'Janey', 'J.', 'James', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '333 J St', 'BLANK',
                     'BLANK', 'BLANK', 'J city', 'GA', '33333', 'BLANK', 'j100', 'General', 'Email', '20210101',
                     'immigrant', 'note', '..\\documents\\BlobExport\\objects\\101010.txt', 'fill', 'r110', 'General',
                     'Email', '20210111', 'citizen^citizenship', 'note', '..\\documents\\BlobExport\\formletters\\J.txt',
                     'fill', '..\\documents\\BlobExport\\objects\\101010.txt',
                     '..\\documents\\BlobExport\\formletters\\J.txt', 'immigrant', 'citizen'],
                    ['Mx.', 'Janey', 'J.', 'James', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '333 J St', 'BLANK',
                     'BLANK', 'BLANK', 'J city', 'GA', '33333', 'BLANK', 'j100', 'General', 'Email', '20210101',
                     'immigrant', 'note', '..\\documents\\BlobExport\\objects\\101010.txt', 'fill', 'r110', 'General',
                     'Email', '20210111', 'citizen^citizenship', 'note', '..\\documents\\BlobExport\\formletters\\J.txt',
                     'fill', '..\\documents\\BlobExport\\objects\\101010.txt',
                     '..\\documents\\BlobExport\\formletters\\J.txt', 'immigrant', 'citizenship']]
        self.assertEqual(expected, result, "Problem with test for appraisal_review, restriction_review.csv")

    def test_error_access_no_delete(self):
        """Test for when the script exits due to a missing appraisal_delete_log."""
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'No_Appraisal_Delete', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_directory} access",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_directory} access", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in access mode.\r\n"
                    "It will remove rows for deleted or restricted letters and columns with PII, "
                    "make copies of the metadata split by calendar year, "
                    "make a copy of the letters to and from constituents organized by topic,"
                    "and make the inventory for the finding aid.\r\n"
                    "No appraisal_delete_log.csv in the output directory. Cannot do access without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error access, no delete")

    def test_error_access_no_restriction(self):
        """Test for when the script exits due to a missing restriction_review.csv."""
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'No_Restriction_Review', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_directory} access",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_directory} access", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in access mode.\r\n"
                    "It will remove rows for deleted or restricted letters and columns with PII, "
                    "make copies of the metadata split by calendar year, "
                    "make a copy of the letters to and from constituents organized by topic,"
                    "and make the inventory for the finding aid.\r\n"
                    "No restriction_review.csv in the output directory. Cannot do access without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error access, no restriction")

    def test_error_appraisal_no_delete(self):
        """Test for when the script exits due to a missing appraisal_delete_log."""
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')
        input_directory = os.path.join('test_data', 'script', 'No_Appraisal_Delete', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_directory} appraisal_delete",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_directory} appraisal_delete", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in appraisal_delete mode.\r\n"
                    "It will delete letters due to appraisal but not change the metadata.\r\n"
                    "No appraisal_delete_log.csv in the output directory. Cannot do appraisal deletion without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error appraisal, no delete")

    def test_error_argument(self):
        """Test for when the script exits due to an argument error."""
        script_path = os.path.join(os.getcwd(), '..', '..', 'css_archiving_format.py')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path}", shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path}", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = "Missing required arguments, input_directory and script_mode\r\n"
        self.assertEqual(expected, result, "Problem with test for error argument, printed error")


if __name__ == '__main__':
    unittest.main()
