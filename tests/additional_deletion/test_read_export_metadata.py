import os
import unittest
from additional_deletion import read_export_metadata


def df_to_list(df):
    """Converts a pandas dataframe into a list for easier comparison to expected results"""
    df.fillna('BLANK', inplace=True)
    df_list = [df.columns.tolist()] + df.values.tolist()
    return df_list

class MyTestCase(unittest.TestCase):

    def test_cms_dif(self):
        """Test for the cms_dif export format"""
        # Makes variables and runs the function being tested.
        input_directory = os.path.join('test_data', 'read_export_metadata', 'cms_dif')
        md_df = read_export_metadata(input_directory, 'cms_dif')

        # Verifies the contents of the df
        result = df_to_list(md_df)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['LETTER', 'Staffer_1', '20210110', '20210110', 'BLANK', '20210110', 'LETTER', 'City One',
                     'GA', '30001', 'USA', '11111', 'CON', '1', 'main', r'in-email\1.txt', 'BLANK',
                     'note_text1', 'COR', '11111', 'LEGAL CASE', 'Y'],
                    ['EMAIL', 'Staffer_2', '20220220', '20220220', 'BLANK', '20220220', 'EMAIL', 'Caseyville',
                     'GA', '30002', 'USA', '22222', 'PRO', '1', 'main', r'in-email\2.txt', 'BLANK',
                     'note_text2', 'COR', '22222', 'MINWAGE', 'Y'],
                    ['EMAIL', 'Staffer_3', '20220330', '20220330', 'BLANK', '20220330', 'EMAIL', 'City Three',
                     'GA', '30003', 'USA', '33333', 'PRO', '1', 'main', r'in-email\3.txt', 'BLANK',
                     'note_text3', 'COR', '33333', 'RIGHTS', 'Y']]
        self.assertEqual(expected, result, "Problem with test for cms_dif")

    def test_css_archiving(self):
        """Test for the css_archiving export format"""
        # Makes variables and runs the function being tested.
        input_directory = os.path.join('test_data', 'read_export_metadata', 'css_arch')
        md_df = read_export_metadata(input_directory, 'css_arch')

        # Verifies the contents of the df
        result = df_to_list(md_df)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['Ms.', 'Ann', 'A.', 'Anderson', 'BLANK', 'MD', 'BLANK', 'BLANK', '123 A St', 'BLANK', 'BLANK',
                     'BLANK', 'A city', 'AL', '12345', 'BLANK', 'a100', 'General', 'Email', '20210101', 'Misc',
                     'academy nomination', '..\\documents\\BlobExport\\objects\\111111.txt', 'BLANK', 'r100',
                     'General', 'Email', '20210111', 'BLANK', 'BLANK',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\111111.txt',
                     '..\\documents\\BlobExport\\indivletters\\000001.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\BlobExport\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email',
                     '20230212', 'B1^B2', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\B1.txt^..\\documents\\BlobExport\\objects\\B2.txt', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\222222.txt', '..\\documents\\BlobExport\\objects\\B1.txt'],
                    ['Mr.', 'Bill', 'B.', 'Blue', 'BLANK', 'BLANK', 'BLANK', 'BLANK', '234 B St', 'Apt 7', 'BLANK',
                     'BLANK', 'B city', 'WY', '23456', 'BLANK', 'b200', 'General', 'Email', '20230202', 'B1^B2',
                     'Note', '..\\documents\\BlobExport\\objects\\222222.txt', 'BLANK', 'r200', 'General', 'Email',
                     '20230212', 'B1^B2', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\B1.txt^..\\documents\\BlobExport\\objects\\B2.txt', 'BLANK',
                     '..\\documents\\BlobExport\\objects\\222222.txt', '..\\documents\\BlobExport\\objects\\B2.txt']]
        self.assertEqual(expected, result, "Problem with test for css_archiving")

    def test_css_dif(self):
        """Test for the css_dif export format"""
        # Makes variables and runs the function being tested.
        input_directory = os.path.join('test_data', 'read_export_metadata', 'css_dif')
        md_df = read_export_metadata(input_directory, 'css_dif')

        # Verifies the contents of the df
        result = df_to_list(md_df)
        expected = [['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                     'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                     'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                     'file_name', 'text'],
                    ['usmail', 'BLANK', 'C', 'BLANK', 'BLANK', 'BLANK', 'BLANK', 'usmail', 'BLANK', 'Smyrna', 'GA',
                     '30080-1944', 'USA', 'OUTGOING', r'..\documents\formletters\Airline Passenger BOR Act2 1999.doc',
                     'Airline Passenger BOR Act2 1999', ' ', 'BLANK', 'Against'],
                    ['usmail', 'BLANK', 'C', '19990331', '19990402', 'BLANK', '19990331', 'usmail', 'INTTAX', ' ',
                     ' ', 'BLANK', 'POLAND', 'OUTGOING', r'..\documents\formletters\inttax.doc', 'inttax.doc', ' ',
                     'BLANK', 'BLANK'],
                    ['usmail', 'BLANK', 'C', '20000427', '20000427', 'BLANK', '20000427', 'usmail', 'TOUR5',
                     'Ellijay', 'GA', '30540', 'USA', 'OUTGOING', r'..\documents\formletters\flag.doc',
                     'flag.doc', ' ', 'BLANK', 'Support']]
        self.assertEqual(expected, result, "Problem with test for css_dif")


if __name__ == '__main__':
    unittest.main()
