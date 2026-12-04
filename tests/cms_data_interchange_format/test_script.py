from datetime import date
import os
import pandas as pd
import shutil
import subprocess
import unittest


def csv_to_list(csv_path, sort=False):
    """Convert the contents of a CSV to a list which contains one list per row for easier comparison
    With the option to sort for ones with inconsistent order in the output"""
    df = pd.read_csv(csv_path, dtype=str)
    df = df.fillna('BLANK')
    csv_list = [df.columns.tolist()] + df.values.tolist()
    if sort:
        csv_list.sort()
    return csv_list


def text_to_list(text_path):
    """Convert the contents of a text file to a list which contains one item per row for easier comparison"""
    with open(text_path, 'r') as file:
        text_list = file.readlines()

    # Remove newline characters
    text_list = [line.strip() for line in text_list]

    return text_list


def make_dir_list(dir_path):
    """Make a list of the files in the folder created by the function to compare to expected results"""
    contents_list = []
    for root, dirs, files in os.walk(dir_path):
        for dir_name in dirs:
            contents_list.append(os.path.join(root, dir_name))
        for file_name in files:
            contents_list.append(os.path.join(root, file_name))
    return contents_list


class MyTestCase(unittest.TestCase):

    def tearDown(self):
        """Remove script outputs and copy of script inputs, if they were made"""
        output_dir = os.path.join('test_data', 'script', 'output_dir')
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)

    def test_access(self):
        """Test for when the script runs correctly in access mode."""
        # Makes a copy of the test data for easier deletion of script outputs.
        shutil.copytree(os.path.join('test_data', 'script', 'access'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        output = subprocess.run(f"python {script_path} {input_directory} access",
                                shell=True, capture_output=True, text=True)

        # Tests the print statement.
        result = output.stdout
        expected = ('\nThe script is running in access mode.\n'
                    'It will remove rows for deleted or restricted letters and columns with PII, '
                    'make copies of the metadata split by calendar year, '
                    'make a copy of the letters to and from constituents organized by topic,'
                    'and make the inventory for the finding aid.\n'
                    '\nFor QC'
                    '\nRows removed for appraisal: 0'
                    '\nRows removed for restriction: 1'
                    '\nStarting topic LEGAL CASE, which has 1 unique document paths in the df'
                    '\nStarting topic MINWAGE, which has 1 unique document paths in the df'
                    '\nStarting topic RIGHTS, which has 3 unique document paths in the df'
                    '\n\nDeleting empty folders at all levels\n')
        self.assertEqual(expected, result, "Problem with test for access, printed statement")

        # Tests the contents of archiving_correspondence_redacted.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'archiving_correspondence_redacted.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_6', '20230630', '20230630', 'BLANK', '20230630', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', '66666', 'NEU',  'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'COR', '66666', 'OPINION', 'Y'],
                    ['EMAIL', 'Staffer_7', '20230730', '20230730', 'BLANK', '20230730', 'EMAIL',
                     'City Seven', 'GA', '30007', 'USA', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['EMAIL', 'Staffer_8', '20230830', '20230830', 'BLANK', '20230830', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access, archiving_correspondence_redacted.csv")

        # Tests the contents of 2021.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2021.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, 2021")

        # Tests the contents of 2022.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2022.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, 2022")

        # Tests the contents of 2023.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2023.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_6', '20230630', '20230630', 'BLANK', '20230630', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', '66666', 'NEU', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'COR', '66666', 'OPINION', 'Y'],
                    ['EMAIL', 'Staffer_7', '20230730', '20230730', 'BLANK', '20230730', 'EMAIL',
                     'City Seven', 'GA', '30007', 'USA', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['EMAIL', 'Staffer_8', '20230830', '20230830', 'BLANK', '20230830', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access, 2023")

        # Tests the contents of undated.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', 'undated.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, undated")

        # Tests the contents of form_letter_metadata.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'form_letter_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['letter_code', 'letter_description', 'document_name', 'owner', 'creation_date', 'revision_date',
                     'archive_flag', 'untitled_1', 'untitled_2', 'untitled_3', 'untitled_4'],
                    ['224246', 'Information:letters opposing Medicaid cuts', 'forms\\224246.doc', '64951300', '20050223',
                     '20060503', 'Closed', 'BD.Medicaidcutsin06budget (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about the proposed budget cuts to Medicaid...', 'BLANK'],
                    ['224328', 'Information:letter in support of funding', 'forms\\224328.doc', '64951298', '20050502',
                     '20140409', 'Closed', 'EDU.MathandScienceFunding (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about funding...', 'BLANK'],
                    ['224873', 'Version:1 Letter_Name:ENV.HR4200 revised', 'forms\\224873.doc', '64951292', '20060413',
                     '20060726', 'Closed', 'ENV.HR4200 revised (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about H.R. 4200...', 'BLANK'],
                    ['224906', 'Version:4 Letter_Name:metter.congress.3/24/07', 'forms\\224906.doc', '64951290', '20070402',
                     '20070402', 'Closed', 'metter.congress on the corner.3/24/07 (version 4)', 'Responding to your message...',
                     'Thank you for taking time to attend...', 'BLANK'],
                    ['225014', 'Version:2 Letter_Name:HC.HealthFreedomAct', 'forms\\225014.doc', '64951293', '20060425',
                     '20060726', 'Closed', 'HC.HealthFreedomAct (version 2)', 'Responding to your message...',
                     'Thank you for your letter regarding H.R. 4282...', 'BLANK'],
                    ['225976', 'Version:2 Letter_Name:FMAP Extension', 'forms\\225976.doc', '64951312', '20100823',
                     '20100823', 'Closed', 'FMAP Extension (version 2)', 'Responding to your message...',
                     'Thank you for contacting me about extending the increases...', 'BLANK'],
                    ['225977', 'Version:1 Letter_Name:FMAP Extension 2010', 'forms\\225977.doc', '64951312', '20100823',
                     '20100823', 'Closed', 'FMAP Extension 2010 (version 1)', 'Responding to your message...',
                     '[Date]Thank you for contacting me about...', 'BLANK'],
                    ['239476', 'JU.FL.113 Protect the First Amendment', 'forms\\239476.doc', '65562958', '20140501',
                     '20140501', 'Approved', 'JU.FL.113 Protect the First Amendment', 'Responding to your message...',
                     '<TAB>Thank you for contacting me about protecting...', 'BLANK'],
                    ['239484', 'ED.FL.113 Common Core', 'forms\\239484.doc', '65562958', '20140501', '20140501', 'Approved',
                     'ED.FL.113 Common Core', 'Responding to your message...',
                     'Thank&nbsp;you for contacting me about the Department of Ed...', 'BLANK'],
                    ['239528', 'MIL.FL.113 HR 231', 'forms\\239528.doc', '65562958', '20140502', '20140502',
                     'Approved', 'MIL.FL.113 HR 231 Establishing a Committee on POW and MIA Affairs',
                     'Responding to your message...', 'Thank you <br /><CR><LF><br /><CR><LF>There is nothing...',
                     'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access, form_letter")

        # Tests the contents of redacted_metadata_qc.csv
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'redacted_metadata_qc.csv')
        result = csv_to_list(csv_path)
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '8', 'BLANK'],
                    ['2021', 'True', '1', '1', 'True'],
                    ['2022', 'True', '2', '2', 'True'],
                    ['2023', 'True', '4', '4', 'True'],
                    ['undated', 'True', '1', '1', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, redacted_metadata_qc")

        # Tests that Correspondence_by_Topic has the expected files.
        by_topic = os.path.join(os.getcwd(), 'test_data', 'script', 'output_dir', 'Correspondence_by_Topic')
        result = make_dir_list(by_topic)
        expected = [os.path.join(by_topic, 'LEGAL CASE'),
                    os.path.join(by_topic, 'MINWAGE'),
                    os.path.join(by_topic, 'RIGHTS'),
                    os.path.join(by_topic, 'LEGAL CASE', 'in-email'),
                    os.path.join(by_topic, 'LEGAL CASE', 'LEGAL CASE_metadata.csv'),
                    os.path.join(by_topic, 'LEGAL CASE', 'in-email', '1.txt'),
                    os.path.join(by_topic, 'MINWAGE', 'in-email'),
                    os.path.join(by_topic, 'MINWAGE', 'MINWAGE_metadata.csv'),
                    os.path.join(by_topic, 'MINWAGE', 'in-email', '2.txt'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom'),
                    os.path.join(by_topic, 'RIGHTS', 'RIGHTS_metadata.csv'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom', '33.txt'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom', '333.txt')]
        self.assertEqual(expected, result, "Problem with test for access, Correspondence_by_Topic")

        # Tests the contents of LEGAL CASE_metadata.csv.
        csv_path = os.path.join(by_topic, 'LEGAL CASE', 'LEGAL CASE_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, LEGAL CASE_metadata.csv")

        # Tests the contents of MINWAGE_metadata.csv.
        csv_path = os.path.join(by_topic, 'MINWAGE', 'MINWAGE_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, MINWAGE_metadata.csv")

        # Tests the contents of RIGHTS_metadata.csv.
        csv_path = os.path.join(by_topic, 'RIGHTS', 'RIGHTS_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt',
                     'BLANK', 'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt',
                     'BLANK', 'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, RIGHTS_metadata.csv")

        # Verifies the contents of topics_sort_complete.txt
        result = text_to_list(os.path.join('test_data', 'script', 'output_dir', 'topics_sort_complete.txt'))
        expected = ['LEGAL CASE', 'MINWAGE', 'RIGHTS']
        self.assertEqual(expected, result, "Problem with test for access, 'topics_sort_complete.txt'")

        # Tests the contents of topics_sort_expected_file_count.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_sort_expected_file_count.csv')
        result = csv_to_list(csv_path)
        expected = [['LEGAL CASE', '1'],
                    ['MINWAGE', '1'],
                    ['RIGHTS', '3']]
        self.assertEqual(expected, result, "Problem with test for access, topics_sort_expected_file_count.csv")

        # Tests the contents of topics_sort_file_not_found.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_sort_file_not_found.csv')
        result = csv_to_list(csv_path)
        expected = [['RIGHTS', r'in-email\3.txt']]
        self.assertEqual(expected, result, "Problem with test for access, topics_sort_file_not_found.csv")

        # Verifies the contents of topics_sort_metadata.csv
        result = csv_to_list(os.path.join('test_data', 'script', 'output_dir', 'topics_sort_metadata.csv'))
        expected = [
            ['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date', 'response_type',
             'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position', '2C_sequence_number',
             'document_type', 'correspondence_document_name', 'correspondence_document_name_present',
             'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
            ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
             'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'TBD', 'BLANK',
             'COR', '11111', 'LEGAL CASE', 'Y'],
            ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
             'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'TBD', 'BLANK',
             'COR', '22222', 'MINWAGE', 'Y'],
            ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
             'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y'],
            ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
             '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y'],
            ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
             'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access, topics_sort_metadata.csv")

        # Tests the contents of finding_aid_inventory.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'finding_aid_inventory.csv')
        result = csv_to_list(csv_path)
        expected = [['title', 'hierarchical relationship', 'description level', 'publish', 'restrictions apply',
                     'date begin', 'date end', 'date type', 'date expression', 'extent portion', 'extent number',
                     'extent type', 'container instance type', 'top container type', 'top container', 'barcode'],
                    ['Constituent Mail Export [electronic files]', '1', 'series', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['Correspondence by Topic [electronic files]', '2', 'file', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['LEGAL CASE [electronic files]', '3', 'file', 'True', 'BLANK', '2021', 'BLANK', 'single',
                     'BLANK', 'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000001', 'collid-access-000001'],
                    ['MINWAGE [electronic files]', '3', 'file', 'True', 'BLANK', '2022', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000002', 'collid-access-000002'],
                    ['RIGHTS [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '1e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000003', 'collid-access-000003'],
                    ['Correspondence Metadata [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000004', 'collid-access-000004'],
                    ['Form Letters [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000005', 'collid-access-000005'],
                    ['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'TBD', 'TBD']]
        self.assertEqual(expected, result, "Problem with test for access, finding_aid_inventory.csv")

    def test_access_restart(self):
        """Test for when the script runs correctly in access_restart mode."""
        # Makes a copy of the test data for easier deletion of script outputs.
        shutil.copytree(os.path.join('test_data', 'script', 'access_restart'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        output = subprocess.run(f"python {script_path} {input_directory} access_restart",
                                shell=True, capture_output=True, text=True)

        # Tests the print statement.
        result = output.stdout
        expected = ('\nThe script is running in access_restart mode.\n'
                    'It will continue copying the letters to and from constituents organized by topic, '
                    'skipping topics already done prior to the script being stopped, '
                    'and make the inventory for the finding aid.'
                    '\nStarting topic MINWAGE, which has 1 unique document paths in the df'
                    '\nStarting topic RIGHTS, which has 3 unique document paths in the df'
                    '\n\nDeleting empty folders at all levels\n')
        self.assertEqual(expected, result, "Problem with test for access_restart, printed statement")

        # Tests the contents of archiving_correspondence_redacted.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'archiving_correspondence_redacted.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_6', '20230630', '20230630', 'BLANK', '20230630', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', '66666', 'NEU', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'COR', '66666', 'OPINION', 'Y'],
                    ['EMAIL', 'Staffer_7', '20230730', '20230730', 'BLANK', '20230730', 'EMAIL',
                     'City Seven', 'GA', '30007', 'USA', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['EMAIL', 'Staffer_8', '20230830', '20230830', 'BLANK', '20230830', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access_restart, archiving_correspondence_redacted.csv")

        # Tests the contents of 2021.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2021.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, 2021")

        # Tests the contents of 2022.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2022.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, 2022")

        # Tests the contents of 2023.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', '2023.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_6', '20230630', '20230630', 'BLANK', '20230630', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', '66666', 'NEU', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'COR', '66666', 'OPINION', 'Y'],
                    ['EMAIL', 'Staffer_7', '20230730', '20230730', 'BLANK', '20230730', 'EMAIL',
                     'City Seven', 'GA', '30007', 'USA', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['EMAIL', 'Staffer_8', '20230830', '20230830', 'BLANK', '20230830', 'EMAIL',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access_restart, 2023")

        # Tests the contents of undated.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'correspondence_metadata_by_year', 'undated.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'BLANK',
                     'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, undated")

        # Tests the contents of form_letter_metadata.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'form_letter_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['letter_code', 'letter_description', 'document_name', 'owner', 'creation_date', 'revision_date',
                     'archive_flag', 'untitled_1', 'untitled_2', 'untitled_3', 'untitled_4'],
                    ['224246', 'Information:letters opposing Medicaid cuts', 'forms\\224246.doc', '64951300',
                     '20050223',
                     '20060503', 'Closed', 'BD.Medicaidcutsin06budget (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about the proposed budget cuts to Medicaid...', 'BLANK'],
                    ['224328', 'Information:letter in support of funding', 'forms\\224328.doc', '64951298', '20050502',
                     '20140409', 'Closed', 'EDU.MathandScienceFunding (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about funding...', 'BLANK'],
                    ['224873', 'Version:1 Letter_Name:ENV.HR4200 revised', 'forms\\224873.doc', '64951292', '20060413',
                     '20060726', 'Closed', 'ENV.HR4200 revised (version 1)', 'Responding to your message...',
                     'Thank you for contacting me about H.R. 4200...', 'BLANK'],
                    ['224906', 'Version:4 Letter_Name:metter.congress.3/24/07', 'forms\\224906.doc', '64951290',
                     '20070402',
                     '20070402', 'Closed', 'metter.congress on the corner.3/24/07 (version 4)',
                     'Responding to your message...',
                     'Thank you for taking time to attend...', 'BLANK'],
                    ['225014', 'Version:2 Letter_Name:HC.HealthFreedomAct', 'forms\\225014.doc', '64951293', '20060425',
                     '20060726', 'Closed', 'HC.HealthFreedomAct (version 2)', 'Responding to your message...',
                     'Thank you for your letter regarding H.R. 4282...', 'BLANK'],
                    ['225976', 'Version:2 Letter_Name:FMAP Extension', 'forms\\225976.doc', '64951312', '20100823',
                     '20100823', 'Closed', 'FMAP Extension (version 2)', 'Responding to your message...',
                     'Thank you for contacting me about extending the increases...', 'BLANK'],
                    ['225977', 'Version:1 Letter_Name:FMAP Extension 2010', 'forms\\225977.doc', '64951312', '20100823',
                     '20100823', 'Closed', 'FMAP Extension 2010 (version 1)', 'Responding to your message...',
                     '[Date]Thank you for contacting me about...', 'BLANK'],
                    ['239476', 'JU.FL.113 Protect the First Amendment', 'forms\\239476.doc', '65562958', '20140501',
                     '20140501', 'Approved', 'JU.FL.113 Protect the First Amendment', 'Responding to your message...',
                     '<TAB>Thank you for contacting me about protecting...', 'BLANK'],
                    ['239484', 'ED.FL.113 Common Core', 'forms\\239484.doc', '65562958', '20140501', '20140501',
                     'Approved',
                     'ED.FL.113 Common Core', 'Responding to your message...',
                     'Thank&nbsp;you for contacting me about the Department of Ed...', 'BLANK'],
                    ['239528', 'MIL.FL.113 HR 231', 'forms\\239528.doc', '65562958', '20140502', '20140502',
                     'Approved', 'MIL.FL.113 HR 231 Establishing a Committee on POW and MIA Affairs',
                     'Responding to your message...', 'Thank you <br /><CR><LF><br /><CR><LF>There is nothing...',
                     'BLANK']]
        self.assertEqual(expected, result, "Problem with test for access_restart, form_letter")

        # Tests the contents of redacted_metadata_qc.csv
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'redacted_metadata_qc.csv')
        result = csv_to_list(csv_path)
        expected = [['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'],
                    ['Full', 'True', 'BLANK', '8', 'BLANK'],
                    ['2021', 'True', '1', '1', 'True'],
                    ['2022', 'True', '2', '2', 'True'],
                    ['2023', 'True', '4', '4', 'True'],
                    ['undated', 'True', '1', '1', 'True']]
        self.assertEqual(expected, result, "Problem with test for access, redacted_metadata_qc")

        # Tests that Correspondence_by_Topic has the expected files.
        by_topic = os.path.join(os.getcwd(), 'test_data', 'script', 'output_dir', 'Correspondence_by_Topic')
        result = make_dir_list(by_topic)
        expected = [os.path.join(by_topic, 'LEGAL CASE'),
                    os.path.join(by_topic, 'MINWAGE'),
                    os.path.join(by_topic, 'RIGHTS'),
                    os.path.join(by_topic, 'LEGAL CASE', 'in-email'),
                    os.path.join(by_topic, 'LEGAL CASE', 'LEGAL CASE_metadata.csv'),
                    os.path.join(by_topic, 'LEGAL CASE', 'in-email', '1.txt'),
                    os.path.join(by_topic, 'MINWAGE', 'in-email'),
                    os.path.join(by_topic, 'MINWAGE', 'MINWAGE_metadata.csv'),
                    os.path.join(by_topic, 'MINWAGE', 'in-email', '2.txt'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom'),
                    os.path.join(by_topic, 'RIGHTS', 'RIGHTS_metadata.csv'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom', '33.txt'),
                    os.path.join(by_topic, 'RIGHTS', 'out-custom', '333.txt')]
        self.assertEqual(expected, result, "Problem with test for access_restart, Correspondence_by_Topic")

        # Tests the contents of LEGAL CASE_metadata.csv.
        csv_path = os.path.join(by_topic, 'LEGAL CASE', 'LEGAL CASE_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'COR', '11111', 'LEGAL CASE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, LEGAL CASE_metadata.csv")

        # Tests the contents of MINWAGE_metadata.csv.
        csv_path = os.path.join(by_topic, 'MINWAGE', 'MINWAGE_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'COR', '22222', 'MINWAGE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, MINWAGE_metadata.csv")

        # Tests the contents of RIGHTS_metadata.csv.
        csv_path = os.path.join(by_topic, 'RIGHTS', 'RIGHTS_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code',
                     'position', '2C_sequence_number', 'document_type', 'correspondence_document_name',
                     'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
                     '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt',
                     'BLANK', 'COR', '33333', 'RIGHTS', 'Y'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt',
                     'BLANK', 'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, RIGHTS_metadata.csv")

        # Verifies the contents of topics_sort_complete.txt
        result = text_to_list(os.path.join('test_data', 'script', 'output_dir', 'topics_sort_complete.txt'))
        expected = ['LEGAL CASE', 'MINWAGE', 'RIGHTS']
        self.assertEqual(expected, result, "Problem with test for access_restart, 'topics_sort_complete.txt'")

        # Tests the contents of topics_sort_expected_file_count.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_sort_expected_file_count.csv')
        result = csv_to_list(csv_path)
        expected = [['LEGAL CASE', '1'],
                    ['MINWAGE', '1'],
                    ['RIGHTS', '3']]
        self.assertEqual(expected, result, "Problem with test for access_restart, topics_sort_expected_file_count.csv")

        # Tests the contents of topics_sort_file_not_found.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_sort_file_not_found.csv')
        result = csv_to_list(csv_path)
        expected = [['RIGHTS', r'in-email\3.txt']]
        self.assertEqual(expected, result, "Problem with test for access_restart, topics_sort_file_not_found.csv")

        # Verifies the contents of topics_sort_metadata.csv
        result = csv_to_list(os.path.join('test_data', 'script', 'output_dir', 'topics_sort_metadata.csv'))
        expected = [
            ['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date', 'response_type',
             'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position', '2C_sequence_number',
             'document_type', 'correspondence_document_name', 'correspondence_document_name_present',
             'file_location', 'code_type', 'code', 'code_description', 'inactive_flag'],
            ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
             'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'TBD', 'BLANK',
             'COR', '11111', 'LEGAL CASE', 'Y'],
            ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
             'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'TBD', 'BLANK',
             'COR', '22222', 'MINWAGE', 'Y'],
            ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
             'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y'],
            ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA',
             '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\33.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y'],
            ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
             'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', r'out-custom\333.txt', 'TBD', 'BLANK',
             'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for access_restart, topics_sort_metadata.csv")

        # Tests the contents of finding_aid_inventory.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'finding_aid_inventory.csv')
        result = csv_to_list(csv_path)
        expected = [['title', 'hierarchical relationship', 'description level', 'publish', 'restrictions apply',
                     'date begin', 'date end', 'date type', 'date expression', 'extent portion', 'extent number',
                     'extent type', 'container instance type', 'top container type', 'top container', 'barcode'],
                    ['Constituent Mail Export [electronic files]', '1', 'series', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['Correspondence by Topic [electronic files]', '2', 'file', 'True', 'BLANK', 'BLANK', 'BLANK',
                     'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'BLANK'],
                    ['LEGAL CASE [electronic files]', '3', 'file', 'True', 'BLANK', '2021', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000001', 'collid-access-000001'],
                    ['MINWAGE [electronic files]', '3', 'file', 'True', 'BLANK', '2022', 'BLANK', 'single', 'BLANK',
                     'Whole', '4e-07', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000002', 'collid-access-000002'],
                    ['RIGHTS [electronic files]', '3', 'file', 'True', 'BLANK', '2023', 'BLANK', 'single', 'BLANK',
                     'Whole', '1e-06', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000003', 'collid-access-000003'],
                    ['Correspondence Metadata [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000004', 'collid-access-000004'],
                    ['Form Letters [electronic files]', '2', 'file', 'True', 'BLANK', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'ER collid-access-000005', 'collid-access-000005'],
                    ['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD',
                     'TBD', 'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                     'TBD', 'TBD']]
        self.assertEqual(expected, result, "Problem with test for access_restart, finding_aid_inventory.csv")

    def test_accession(self):
        """Test for when the script runs correctly in accession mode"""
        # Makes a copy of the test data for easier deletion of script outputs.
        shutil.copytree(os.path.join('test_data', 'script', 'accession'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        output = subprocess.run(f"python {script_path} {input_directory} accession",
                                shell=True, capture_output=True, text=True)

        # Tests the print statement.
        result = output.stdout
        expected = ('\nThe script is running in accession mode.\n'
                    'It will produce usability reports and not change the export.\n')
        self.assertEqual(expected, result, "Problem with test for accession, printed statement")

        # Tests the contents of the metadata_formatting_errors_date_out.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'metadata_formatting_errors_date_out.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '2022 Feb', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'Georgia', '30002', 'USA', '22222', 'PRO', '1', 'main', 'in-email\\2.txt', 'BLANK',
                     'Letter of Recommendation', 'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '2022-03-30', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', 'forms\\1.txt', 'BLANK',
                     'CASEWORK', 'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for accession, metadata_formatting_errors_date_out.csv")

        # Tests the contents of the metadata_formatting_errors_state.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'metadata_formatting_errors_state.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_2', '20220220', '2022 Feb', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'Georgia', '30002', 'USA', '22222', 'PRO', '1', 'main', 'in-email\\2.txt', 'BLANK',
                     'Letter of Recommendation', 'COR', '22222', 'MINWAGE', 'Y']]
        self.assertEqual(expected, result, "Problem with test for accession, metadata_formatting_errors_state.csv")

        # Tests the contents of the topics_report.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'topics_report.csv')
        result = csv_to_list(csv_path)
        expected = [['Topic', 'Topic_Count'],
                    ['RIGHTS', '3'],
                    ['LEGAL CASE', '2'],
                    ['MINWAGE', '1']]
        self.assertEqual(expected, result, "Problem with test for accession, topics_report.csv")

        # Tests the contents of the usability_report_matching.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_matching.csv')
        result = csv_to_list(csv_path)
        expected = [['Category', 'Row/File_Count', 'Row_Percent'],
                    ['Match', '4', '67%'],
                    ['Metadata_Only', '2', '33%'],
                    ['Metadata_Blank', '0', '0%'],
                    ['Directory_Only', '1', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_matching.csv")

        # Tests the contents of the usability_report_matching_details.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_matching_details.csv')
        result = csv_to_list(csv_path, sort=True)
        expected = [['Category', 'Path'],
                    ['Directory Only', f'{input_directory.lower()}\\documents\\out-custom\\1002.txt'],
                    ['Metadata Only', f'{input_directory.lower()}\\documents\\in-email\\3.txt'],
                    ['Metadata Only', f'{input_directory.lower()}\\documents\\out-custom\\100x.txt']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_matching_details.csv")

        # Tests the contents of the usability_report_metadata.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'usability_report_metadata.csv')
        result = csv_to_list(csv_path)
        expected = [['Column_Name', 'Present', 'Blank_Count', 'Blank_Percent', 'Formatting_Errors'],
                    ['city', 'True', '0', '0.0', 'uncheckable'],
                    ['state', 'True', '0', '0.0', '1'],
                    ['zip_code', 'True', '0', '0.0', '0'],
                    ['country', 'True', '0', '0.0', 'uncheckable'],
                    ['correspondence_type', 'True', '0', '0.0', 'uncheckable'],
                    ['staff', 'True', '0', '0.0', 'uncheckable'],
                    ['date_in', 'True', '1', '16.67', '0'],
                    ['date_out', 'True', '1', '16.67', '2'],
                    ['tickler_date', 'True', '6', '100.0', '0'],
                    ['update_date', 'True', '1', '16.67', '0'],
                    ['response_type', 'True', '0', '0.0', 'uncheckable'],
                    ['correspondence_code', 'True', '0', '0.0', 'uncheckable'],
                    ['position', 'True', '0', '0.0', 'uncheckable'],
                    ['2C_sequence_number', 'True', '0', '0.0', 'uncheckable'],
                    ['document_type', 'True', '0', '0.0', 'uncheckable'],
                    ['correspondence_document_name', 'True', '0', '0.0', '0'],
                    ['file_location', 'True', '6', '100.0', 'uncheckable'],
                    ['correspondence_text', 'True', '0', '0.0', 'uncheckable'],
                    ['code_type', 'True', '0', '0.0', 'uncheckable'],
                    ['code', 'True', '0', '0.0', 'uncheckable'],
                    ['code_description', 'True', '0', '0.0', 'uncheckable'],
                    ['inactive_flag', 'True', '0', '0.0', 'uncheckable']]
        self.assertEqual(expected, result, "Problem with test for accession, usability_report_metadata.csv")

    def test_appraisal_delete(self):
        """Test for when the script runs correctly in appraisal_delete mode."""
        # Makes a copy of the test data in the repo, since the script alters the data by deleting files.
        shutil.copytree(os.path.join('test_data', 'script', 'appraisal_delete'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        output = subprocess.run(f"python {script_path} {input_directory} appraisal_delete",
                                shell=True, capture_output=True, text=True)

        # Tests the print statement.
        result = output.stdout
        expected = ('\nThe script is running in appraisal_delete mode.\n'
                    'It will delete letters due to appraisal but not change the metadata.\n')
        self.assertEqual(expected, result, "Problem with test for appraisal, printed statement")

        # Tests the contents of the file deletion log.
        today = date.today().strftime('%Y-%m-%d')
        csv_path = os.path.join('test_data', 'script', 'output_dir', f"file_deletion_log_{today}.csv")
        result = csv_to_list(csv_path)
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    [os.path.join(input_directory, 'documents', 'in-email', '2.txt'),
                     '0.1', today, today, 'BFC30C1C407A46A42D322B493E783D8A', 'Recommendation'],
                    [os.path.join(input_directory, 'documents', 'in-email', '3.txt'),
                     '0.2', today, today, '3372E0A98AEBE7DB66A368010DB78AF3', 'Casework'],
                    [os.path.join(input_directory, 'documents', 'out-custom', '1003.txt'),
                     '2.8', today, today, '2F48B70AB29E2B466768B6897A1640E2', 'Routine_Office']]
        self.assertEqual(expected, result, "Problem with test for appraisal, file_delete_log.csv")

        # Tests the contents of the input_directory, that all files that should be deleted are gone.
        doc_path = os.path.join(input_directory, 'documents')
        result = make_dir_list(doc_path)
        expected = [os.path.join(doc_path, 'forms'),
                    os.path.join(doc_path, 'in-email'),
                    os.path.join(doc_path, 'out-custom'),
                    os.path.join(doc_path, 'forms', '1.txt'),
                    os.path.join(doc_path, 'in-email', 'case_name.txt'),
                    os.path.join(doc_path, 'out-custom', '1001.txt'),
                    os.path.join(doc_path, 'out-custom', '1002.txt')]
        self.assertEqual(expected, result, "Problem with test for appraisal, input_directory contents")

    def test_appraisal_review(self):
        """Test for when the script runs correctly in appraisal_review mode."""
        # Makes a copy of the test data for easier deletion of script outputs.
        shutil.copytree(os.path.join('test_data', 'script', 'appraisal_review'),
                        os.path.join('test_data', 'script', 'output_dir'))

        # Runs the script.
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_directory = os.path.join('test_data', 'script', 'output_dir', 'constituent_mail_export')
        output = subprocess.run(f"python {script_path} {input_directory} appraisal_review",
                                shell=True, capture_output=True, text=True)

        # Tests the print statement.
        result = output.stdout
        expected = ('\nThe script is running in appraisal_review mode.\n'
                    'It will produce reports to review for appraisal and restriction decisions and not change the export.\n')
        self.assertEqual(expected, result, "Problem with test for appraisal, printed statement")

        # Tests the contents of the appraisal check log.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'appraisal_check_log.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag',
                     'Appraisal_Category'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', 'in-email\\case_name.txt', 'BLANK',
                     'note text 1', 'COR', '11111', 'LEGAL CASE', 'Y', 'Casework'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', 'out-custom\\1001.txt', 'BLANK',
                     'note text 1', 'COR', '11111', 'LEGAL CASE', 'Y', 'Casework']]
        self.assertEqual(expected, result, "Problem with test for appraisal, appraisal_check_log.csv")

        # Tests the contents of the appraisal_delete_log.csv.
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'appraisal_delete_log.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag',
                     'Appraisal_Category'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', 'in-email\\2.txt', 'BLANK',
                     'Letter of Recommendation', 'COR', '22222', 'MINWAGE', 'Y', 'Recommendation'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', 'forms\\1.txt', 'BLANK', 'CASEWORK',
                     'COR', '33333', 'RIGHTS', 'Y', 'Casework'],
                    ['EMAIL', 'Staffer_3', '20230330', '20230330', 'BLANK', '20230330', 'EMAIL', 'City One',
                     'GA', '30001', 'USA', '33333', 'PRO', '1', 'main', 'out-custom\\1002.txt', 'BLANK',
                     'Recommendation for legislation', 'COR', '33333', 'RIGHTS', 'Y', 'Recommendation'],
                    ['EMAIL', 'Staffer_3', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'EMAIL', 'City One', 'GA', '30001',
                     'USA', '33333', 'PRO', '1', 'main', 'in-email\\3.txt', 'BLANK', 'Add to case work file',
                     'COR', '33333', 'RIGHTS', 'Y', 'Casework'],
                    ['EMAIL', 'Staffer_8', '20230817', '20230818', 'BLANK', '20230818', 'EMAIL', 'City Egt', 'GA',
                     '30008', 'USA', '88888', 'NEU', '1', 'main', 'out-custom\\1003.txt', 'BLANK', 'Info about eight',
                     'COR', '88888', 'Flag Request', 'Y', 'Routine_Office']]
        self.assertEqual(expected, result, "Problem with test for appraisal, appraisal_delete_log.csv")

        # Tests the contents of restriction_review.csv
        csv_path = os.path.join('test_data', 'script', 'output_dir', 'restriction_review.csv')
        result = csv_to_list(csv_path)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['EMAIL', 'Staffer_6', '20230616', '20230617', 'BLANK', '20230617', 'EMAIL', 'City Six', 'GA',
                     '30006', 'USA', '66666', 'CON', '1', 'main', 'out-custom\\6006.txt', 'BLANK',
                     'Info about six', 'COR', '66666', 'immigration', 'Y'],
                    ['EMAIL', 'Staffer_7', '20230717', '20230718', 'BLANK', '20230718', 'EMAIL', 'City Svn', 'GA',
                     '30007', 'USA', '77777', 'NEU', '1', 'main', 'out-custom\\7007.txt', 'BLANK',
                     'Info about seven', 'COR', '77777', 'citizenship', 'Y']]
        self.assertEqual(expected, result, "Problem with test for appraisal, restriction_review.csv")

    def test_error_access_no_delete(self):
        """Test for when there is no appraisal_delete_log.csv in access mode"""
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_path = os.path.join('test_data', 'script', 'no_delete', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_path} access",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_path} access", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in access mode.\r\n"
                    "It will remove rows for deleted or restricted letters and columns with PII, "
                    "make copies of the metadata split by calendar year, "
                    "make a copy of the letters to and from constituents organized by topic,"
                    "and make the inventory for the finding aid.\r\n"
                    "No appraisal_delete_log.csv in the output directory. Cannot do access without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error access, no_delete")

    def test_error_access_no_restrict(self):
        """Test for when there is no restriction_review.csv in appraisal mode"""
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_path = os.path.join('test_data', 'script', 'no_restrict', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_path} access",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_path} access", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in access mode.\r\n"
                    "It will remove rows for deleted or restricted letters and columns with PII, "
                    "make copies of the metadata split by calendar year, "
                    "make a copy of the letters to and from constituents organized by topic,"
                    "and make the inventory for the finding aid.\r\n"
                    "No restriction_review.csv in the output directory. Cannot do access without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error access, no_restrict")

    def test_error_appraisal_no_delete(self):
        """Test for when there is no appraisal_delete_log.csv in appraisal_delete mode"""
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')
        input_path = os.path.join('test_data', 'script', 'no_delete', 'constituent_mail_export')

        # Runs the script and tests that it exits.
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run(f"python {script_path} {input_path} appraisal_delete",
                           shell=True, check=True, stdout=subprocess.PIPE)

        # Runs the script and tests that it prints the correct error.
        output = subprocess.run(f"python {script_path} {input_path} appraisal_delete", shell=True, stdout=subprocess.PIPE)
        result = output.stdout.decode('utf-8')
        expected = ("\r\nThe script is running in appraisal_delete mode.\r\n"
                    "It will delete letters due to appraisal but not change the metadata.\r\n"
                    "No appraisal_delete_log.csv in the output directory. Cannot do appraisal deletion without it.\r\n")
        self.assertEqual(expected, result, "Problem with test for error appraisal, no_delete")

    def test_error_argument(self):
        """Test for when the script exits due to an argument error."""
        script_path = os.path.join(os.getcwd(), '..', '..', 'cms_data_interchange_format.py')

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

