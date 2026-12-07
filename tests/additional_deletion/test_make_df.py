import unittest
from additional_deletion import make_df
from test_read_export_metadata import df_to_list


class MyTestCase(unittest.TestCase):

    def test_cms_dif(self):
        """Test for the cms_dif export format"""
        # Makes variables and runs the function being tested.
        file_path = '..\\documents\\folder\\file.txt'
        df_match = make_df('cms_dif', file_path)

        # Verifies the contents of the df
        result = df_to_list(df_match)
        expected = [['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                     'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                     '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                     'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\folder\\file.txt', 'x', 'x', 'x', 'x', 'x', 'x']]
        self.assertEqual(expected, result, "Problem with test for cms_dif")

    def test_css_archiving(self):
        """Test for the css_archiving export format"""
        # Makes variables and runs the function being tested.
        file_path = '..\\documents\\file.txt'
        df_match = make_df('css_arch', file_path)

        # Verifies the contents of the df
        result = df_to_list(df_match)
        expected = [['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                     'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                     'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                     'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                     'in_document_name_split', 'out_document_name_split'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\file.txt', '..\\documents\\file.txt']]
        self.assertEqual(expected, result, "Problem with test for css_archiving")

    def test_css_dif(self):
        """Test for the css_dif export format"""
        # Makes variables and runs the function being tested.
        file_path = '..\\documents\\folder1\\folder2\\file.txt'
        df_match = make_df('css_dif', file_path)

        # Verifies the contents of the df
        result = df_to_list(df_match)
        expected = [['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                     'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                     'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                     'file_name', 'text'],
                    ['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                     '..\\documents\\folder1\\folder2\\file.txt', 'x', 'x', 'x', 'x']]
        self.assertEqual(expected, result, "Problem with test for css_dif")


if __name__ == '__main__':
    unittest.main()
