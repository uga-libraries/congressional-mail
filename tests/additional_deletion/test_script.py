from datetime import date
import os
import pandas as pd
import subprocess
import unittest


def csv_to_list(csv_path):
    """Convert the contents of a CSV to a list which contains one list per row for easier comparison"""
    df = pd.read_csv(csv_path, dtype=str)
    df.fillna('BLANK', inplace=True)
    csv_list = [df.columns.tolist()] + df.values.tolist()
    return csv_list


class MyTestCase(unittest.TestCase):

    def setUp(self):
        """Variables used in all the tests"""
        # NOTE: the created date needs to be updated to match the local copy of test data
        self.created = '2026-12-11'
        self.deleted = date.today().strftime('%Y-%m-%d')

    def tearDown(self):
        """Delete the script outputs"""
        log_names = ['appraisal_delete_log_addition.csv', 'file_deletion_log_addition.csv']
        for log_name in log_names:
            log_path = os.path.join('test_data', 'script', log_name)
            if os.path.exists(log_path):
                os.remove(log_path)

    def test_cms_dif(self):
        """Test for the cms_dif format. The file to delete are not in subfolders, and 1 file is not in the metadata"""
        # Runs the script.
        script_path = os.path.join('..', '..', 'additional_deletion.py')
        delete_directory = os.path.join('test_data', 'script', 'cms_dif', 'delete')
        input_directory = os.path.join('test_data', 'script', 'cms_dif', 'export')
        output_directory = os.path.join('test_data', 'script')
        subprocess.run(f"python {script_path} cms_dif {delete_directory} {input_directory} {output_directory}",
                       shell=True)

        # Verifies the contents of the appraisal log.
        result = csv_to_list(os.path.join('test_data', 'script', 'appraisal_delete_log_addition.csv'))
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', '..\\documents\\a1.txt', 'BLANK',
                     'note_text1', 'COR', '11111', 'LEGAL CASE', 'Y'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\no_match.txt', 'x', 'x', 'x', 'x', 'x', 'x']]
        self.assertEqual(expected, result, "Problem with test for cms_dif, appraisal")

        # Verifies the contents of the deletion log.
        result = csv_to_list(os.path.join('test_data', 'script', 'file_deletion_log_addition.csv'))
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['test_data\\script\\cms_dif\\delete\\a1.txt', '0.2', self.created, self.deleted,
                     '9DF1607BEECF9E22F6942767A90CF3F5', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\cms_dif\\delete\\no_match.txt', '0.5', self.created, self.deleted,
                     'FF7A46C670E7F1906A3E02F001EC458B', 'ADD REASON FOR DELETION'],]
        self.assertEqual(expected, result, "Problem with test for cms_dif, deletion")

    def test_css_arch(self):
        """Test for the css_archiving format. The files to delete are in subfolders."""
        # Runs the script.
        script_path = os.path.join('..', '..', 'additional_deletion.py')
        delete_directory = os.path.join('test_data', 'script', 'css_archiving', 'delete')
        input_directory = os.path.join('test_data', 'script', 'css_archiving', 'export')
        output_directory = os.path.join('test_data', 'script')
        subprocess.run(f"python {script_path} css_arch {delete_directory} {input_directory} {output_directory}", shell=True)

        # Verifies the contents of the appraisal log.
        result = csv_to_list(os.path.join('test_data', 'script', 'appraisal_delete_log_addition.csv'))
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nom', '..\\documents\\objects\\111111.txt^..\\documents\\1.txt', 'BLANK', 'r100',
                     'General', 'Email', '20210111', 'BLANK', 'BLANK', '..\\documents\\forms\\answer.txt', 'BLANK',
                     '..\\documents\\objects\\111111.txt', '..\\documents\\forms\\answer.txt'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nom', '..\\documents\\objects\\111111.txt^..\\documents\\1.txt', 'BLANK', 'r100',
                     'General', 'Email', '20210111', 'BLANK', 'BLANK', '..\\documents\\forms\\answer.txt', 'BLANK',
                     '..\\documents\\1.txt', '..\\documents\\forms\\answer.txt'],
                    ['Mx.', 'Elan', 'E.', 'Evans', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '567 E St', 'BLANK', 'BLANK',
                     'BLANK', 'E city', 'DE', '56789', 'BLANK', 'e500', 'General', 'Email', '20260505', 'Misc',
                     'Note', '..\\documents\\objects\\01.txt^..\\documents\\objects\\02.txt', 'BLANK', 'r500',
                     'General', 'Email', '20260515', 'E', 'BLANK', '..\\documents\\forms\\answer.txt', 'BLANK',
                     '..\\documents\\objects\\01.txt', '..\\documents\\forms\\answer.txt'],
                    ['Mx.', 'Elan', 'E.', 'Evans', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '567 E St', 'BLANK', 'BLANK',
                     'BLANK', 'E city', 'DE', '56789', 'BLANK', 'e500', 'General', 'Email', '20260505', 'Misc',
                     'Note', '..\\documents\\objects\\01.txt^..\\documents\\objects\\02.txt', 'BLANK', 'r500',
                     'General', 'Email', '20260515', 'E', 'BLANK', '..\\documents\\forms\\answer.txt', 'BLANK',
                     '..\\documents\\objects\\02.txt', '..\\documents\\forms\\answer.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1',
                     'Note', '..\\documents\\objects\\level2\\file2.txt', 'BLANK', 'r200', 'General', 'Email',
                     '20230212', 'B1', 'BLANK', '..\\documents\\responses\\A\\a1.txt', 'BLANK',
                     '..\\documents\\objects\\level2\\file2.txt', '..\\documents\\responses\\A\\a1.txt'],
                    ['Mr.', 'Clive', 'C.', 'Cooper', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '345 C St', 'BLANK', 'BLANK',
                     'BLANK', 'C city', 'CO', '34567', 'BLANK', 'c300', 'General', 'Email', '20240303', 'Misc',
                     'Maybe case work', '..\\documents\\objects\\level2\\level3\\file3.txt', 'BLANK', 'r300',
                     'General', 'Email', '20240313', 'B1', 'BLANK', '..\\documents\\responses\\ag.txt', 'BLANK',
                     '..\\documents\\objects\\level2\\level3\\file3.txt', '..\\documents\\responses\\ag.txt'],
                    ['Mx.', 'Fran', 'F.', 'Frances', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'FL', '67890', 'BLANK', 'f600', 'General', 'Email', '20220606', 'Misc',
                     'Note', '..\\documents\\objects\\7890.txt', 'BLANK', 'r600', 'General', 'Email', '20220616', 'F',
                     'BLANK', '..\\documents\\answer.txt^..\\documents\\responses\\r1.txt^..\\documents\\answer2.txt',
                     'BLANK', '..\\documents\\objects\\7890.txt', '..\\documents\\answer.txt'],
                    ['Mx.', 'Fran', 'F.', 'Frances', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'FL', '67890', 'BLANK', 'f600', 'General', 'Email', '20220606', 'Misc',
                     'Note', '..\\documents\\objects\\7890.txt', 'BLANK', 'r600', 'General', 'Email', '20220616', 'F',
                     'BLANK', '..\\documents\\answer.txt^..\\documents\\responses\\r1.txt^..\\documents\\answer2.txt',
                     'BLANK', '..\\documents\\objects\\7890.txt', '..\\documents\\responses\\r1.txt'],
                    ['Mx.', 'Fran', 'F.', 'Frances', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '678 F St', 'BLANK', 'BLANK',
                     'BLANK', 'F city', 'FL', '67890', 'BLANK', 'f600', 'General', 'Email', '20220606', 'Misc',
                     'Note', '..\\documents\\objects\\7890.txt', 'BLANK', 'r600', 'General', 'Email', '20220616', 'F',
                     'BLANK', '..\\documents\\answer.txt^..\\documents\\responses\\r1.txt^..\\documents\\answer2.txt',
                     'BLANK', '..\\documents\\objects\\7890.txt', '..\\documents\\answer2.txt'],
                    ['Mx.', 'Deee', 'D.', 'Dupree', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '456 D St', 'BLANK', 'BLANK',
                     'BLANK', 'D city', 'WI', '45678', 'BLANK', 'd400', 'General', 'Email', '20250404', 'Misc',
                     'Note', '..\\documents\\objects\\12345.txt', 'BLANK', 'r400', 'General', 'Email', '20250414',
                     'D', 'BLANK', '..\\documents\\responses\\A\\a2.txt', 'BLANK',
                     '..\\documents\\objects\\12345.txt', '..\\documents\\responses\\A\\a2.txt']]
        self.assertEqual(expected, result, "Problem with test for css_arch, appraisal")

        # Verifies the contents of the deletion log.
        result = csv_to_list(os.path.join('test_data', 'script', 'file_deletion_log_addition.csv'))
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['test_data\\script\\css_archiving\\delete\\1.txt', '0.5', self.created, self.deleted,
                     '4324FD18F37619EAF1E0C5F044274517', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\01.txt', '0.1', self.created,
                     self.deleted, '6CE611DF66C3CE132015593A38D0C4A6', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\02.txt', '0.1', self.created,
                     self.deleted, '4ED92F6378FB98B0049DDD791F81B173', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\level2\\file2.txt', '0.4', self.created,
                     self.deleted, '03A4381EFFF11EBE398614436568DADC', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\objects\\level2\\level3\\file3.txt', '1.0',
                     self.created, self.deleted, '160DD4909B89C71B0FE27E58BE98BD03', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\ag.txt', '0.2', self.created,
                     self.deleted, '6F154E6892C215946B13275AAB85D06F', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\r1.txt', '0.4', self.created,
                     self.deleted, 'ED2FB3DF0671BFFF16544F12A1235264', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\A\\a1.txt', '0.1', self.created,
                     self.deleted, '958BEA287D6CB9971385F8B20700BB4F', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_archiving\\delete\\responses\\A\\a2.txt', '0.1', self.created,
                     self.deleted, '44EE9151EA5889DACB2B64A64467C90C', 'ADD REASON FOR DELETION']]
        self.assertEqual(expected, result, "Problem with test for css_arch, deletion")

    def test_css_dif(self):
        """Test for the css_dif format. The files to delete are not in subfolders and file3.txt is in the metadata twice."""
        # Runs the script.
        script_path = os.path.join('..', '..', 'additional_deletion.py')
        delete_directory = os.path.join('test_data', 'script', 'css_dif', 'delete')
        input_directory = os.path.join('test_data', 'script', 'css_dif', 'export')
        output_directory = os.path.join('test_data', 'script')
        subprocess.run(f"python {script_path} css_dif {delete_directory} {input_directory} {output_directory}", shell=True)

        # Verifies the contents of the appraisal log.
        result = csv_to_list(os.path.join('test_data', 'script', 'appraisal_delete_log_addition.csv'))
        expected = [['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                    'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                    'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                    'file_name', 'text'],
                    ['usmail', 'BLANK', 'C', '20000427', '20000427', 'BLANK', '20000427', 'usmail', 'TOUR5', 'Ellijay',
                     'GA', '30540', 'USA', 'OUTGOING', '..\\documents\\1.txt', '1.txt', ' ', 'BLANK', 'Support'],
                    ['usmail', 'BLANK', 'C', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'usmail', 'BLANK', 'Smyrna', 'GA',
                     '30080-1944', 'USA', 'OUTGOING', '..\\documents\\file3.txt', 'file3.txt', ' ', 'BLANK', 'Against'],
                    ['usmail', 'BLANK', 'C', '19990331', '19990402', 'BLANK', '19990331', 'usmail', 'INTTAX', ' ', ' ',
                     'BLANK', 'POLAND', 'OUTGOING', '..\\documents\\file3.txt', 'file3.txt', ' ', 'BLANK', 'BLANK']]
        self.assertEqual(expected, result, "Problem with test for css_dif, appraisal")

        # Verifies the contents of the deletion log.
        result = csv_to_list(os.path.join('test_data', 'script', 'file_deletion_log_addition.csv'))
        expected = [['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'],
                    ['test_data\\script\\css_dif\\delete\\1.txt', '0.5', self.created, self.deleted,
                     '601D828FBB57D834291B7FE2433F81F4', 'ADD REASON FOR DELETION'],
                    ['test_data\\script\\css_dif\\delete\\file3.txt', '1.0', self.created, self.deleted,
                     'E48EA76394FDC1FB2904CD8A543DE2DF', 'ADD REASON FOR DELETION']]
        self.assertEqual(expected, result, "Problem with test for css_dif, deletion")


if __name__ == '__main__':
    unittest.main()
