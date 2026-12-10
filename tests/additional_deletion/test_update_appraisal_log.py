import os
import pandas as pd
import unittest
from additional_deletion import update_appraisal_log
from test_script import csv_to_list


class MyTestCase(unittest.TestCase):

    def tearDown(self):
        """Delete the function output, if made"""
        log_path = os.path.join('test_data', 'update_appraisal_log', 'appraisal_delete_log_addition.csv')
        if os.path.exists(log_path):
            os.remove(log_path)

    def test_cms_dif(self):
        """Test for the cms_dif export format, when the document is in the metadata df twice"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'cms_dif_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\out-email\\1001.txt'
        update_appraisal_log(output_directory, 'cms_dif', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'..\documents\out-email\1001.txt', 'BLANK',
                     'note_text1', 'COR', '11111', 'LEGAL CASE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'..\documents\out-email\1001.txt', 'BLANK',
                     'note_text3', 'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for cms_dif")

    def test_cms_dif_none(self):
        """Test for the cms_dif export format, when the file path is not in the metadata df
        (a file of that name is in a different location)"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'cms_dif_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\no_match\\1001.txt'
        update_appraisal_log(output_directory, 'cms_dif', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\no_match\\1001.txt', 'x', 'x', 'x', 'x', 'x', 'x']]
        self.assertEqual(expected, result, "Problem with test for cms_dif_none")

    def test_css_archiving(self):
        """Test for the css_archiving export format, when the document is in the "in" metadata once and "out" twice"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'css_arch_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\attach\\private.txt'
        update_appraisal_log(output_directory, 'css_arch', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\attach\\private.txt^..\\documents\\objects\\111111.txt',
                     'BLANK', 'r100', 'General', 'Email', '20210111', 'BLANK', 'BLANK',
                     '..\\documents\\indivletters\\000001.txt', 'BLANK', '..\\documents\\attach\\private.txt',
                     '..\\documents\\indivletters\\000001.txt'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\attach\\private.txt^..\\documents\\objects\\111111.txt',
                     'BLANK', 'r100', 'General', 'Email', '20210111', 'BLANK', 'BLANK',
                     '..\\documents\\indivletters\\000001.txt', 'BLANK', '..\\documents\\objects\\111111.txt',
                     '..\\documents\\indivletters\\000001.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', 'BLANK', '..\\documents\\form\\B1.txt^..\\documents\\attach\\private.txt', 'BLANK',
                     '..\\documents\\objects\\222222.txt', '..\\documents\\form\\B1.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', 'BLANK', '..\\documents\\form\\B1.txt^..\\documents\\attach\\private.txt', 'BLANK',
                     '..\\documents\\objects\\222222.txt', '..\\documents\\attach\\private.txt'],
                    ['Ms.', 'C', 'BLANK', 'Cee', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '123 C St', 'BLANK', 'BLANK',
                     'BLANK', 'C city', 'CO', '34567', 'BLANK', 'c100', 'General', 'Email', '20210101', 'Misc',
                     'BLANK', '..\\documents\\objects\\333333.txt', 'BLANK', 'r100', 'General', 'Email', '20210111',
                     'BLANK', 'BLANK', '..\\documents\\attach\\private.txt', 'BLANK',
                     '..\\documents\\objects\\333333.txt', '..\\documents\\attach\\private.txt']]
        self.assertEqual(expected, result, "Problem with test for css_archiving")

    def test_css_archiving_none(self):
        """Test for the css_archiving export format, when the file path is not in the metadata"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'css_arch_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\no_match\\no_match.txt'
        update_appraisal_log(output_directory, 'css_arch', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\no_match\\no_match.txt', '..\\documents\\no_match\\no_match.txt']]
        self.assertEqual(expected, result, "Problem with test for css_archiving_none")

    def test_css_dif(self):
        """Test for the css_dif export format, when the document is in the metadata once"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'css_dif_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\formletters\\flag.doc'
        update_appraisal_log(output_directory, 'css_dif', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                     'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                     'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                     'file_name', 'text'],
                    ['usmail', 'BLANK', 'C', '20000427', '20000427', 'BLANK', '20000427', 'usmail', 'TOUR5',
                     'Ellijay', 'GA', '30540', 'USA', 'OUTGOING', r'..\documents\formletters\flag.doc',
                     'flag.doc', ' ', 'BLANK', 'Support']]
        self.assertEqual(expected, result, "Problem with test for css_dif")

    def test_css_dif_none(self):
        """Test for the css_dif export format, when the file path is not in the metadata"""
        # Makes variables and runs the function being tested.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'css_dif_md.csv'), dtype=str)
        appraise_file_path = '..\\documents\\formletters\\no_match.doc'
        update_appraisal_log(output_directory, 'css_dif', md_df, appraise_file_path)

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                     'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                     'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                     'file_name', 'text'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\formletters\\no_match.doc', 'x', 'x', 'x', 'x']]
        self.assertEqual(expected, result, "Problem with test for css_dif_none")

    def test_log_exists(self):
        """Test for the log already exists and should be added to"""
        # Makes variables and runs the function being tested twice.
        output_directory = os.path.join('test_data', 'update_appraisal_log')
        md_df = pd.read_csv(os.path.join(output_directory, 'css_arch_md.csv'), dtype=str)
        update_appraisal_log(output_directory, 'css_arch', md_df, '..\\documents\\indivletters\\000001.txt')
        update_appraisal_log(output_directory, 'css_arch', md_df, '..\\documents\\objects\\222222.txt')

        # Verifies the contents of the log
        result = csv_to_list(os.path.join(output_directory, 'appraisal_delete_log_addition.csv'))
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\attach\\private.txt^..\\documents\\objects\\111111.txt',
                     'BLANK', 'r100', 'General', 'Email', '20210111', 'BLANK', 'BLANK',
                     '..\\documents\\indivletters\\000001.txt', 'BLANK', '..\\documents\\attach\\private.txt',
                     '..\\documents\\indivletters\\000001.txt'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\attach\\private.txt^..\\documents\\objects\\111111.txt',
                     'BLANK', 'r100', 'General', 'Email', '20210111', 'BLANK', 'BLANK',
                     '..\\documents\\indivletters\\000001.txt', 'BLANK', '..\\documents\\objects\\111111.txt',
                     '..\\documents\\indivletters\\000001.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', 'BLANK', '..\\documents\\form\\B1.txt^..\\documents\\attach\\private.txt', 'BLANK',
                     '..\\documents\\objects\\222222.txt', '..\\documents\\form\\B1.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email', '20230212',
                     'B1^B2', 'BLANK', '..\\documents\\form\\B1.txt^..\\documents\\attach\\private.txt', 'BLANK',
                     '..\\documents\\objects\\222222.txt', '..\\documents\\attach\\private.txt'],]
        self.assertEqual(expected, result, "Problem with test for log_exists")

if __name__ == '__main__':
    unittest.main()
