import os
import unittest
from topic_merge import check_arguments


class MyTestCase(unittest.TestCase):

    def test_correct(self):
        """Test for when both correct arguments are provided"""
        valid_dir = os.path.join(os.getcwd(), 'check_arguments', 'correspondence_by_topic')
        valid_md = os.path.join(os.getcwd(), 'check_arguments', 'topic_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', valid_dir, valid_md])
        self.assertEqual(valid_dir, topic_dir, "Problem with test for correct, topic_directory")
        self.assertEqual(['current_topic', 'merge_topic'], df.columns.tolist(), "Problem with test for correct, df columns")
        self.assertEqual(5, len(df.index), "Problem with test for correct, df row count")
        self.assertEqual([], errors_list, "Problem with test for correct, errors_list")
        
    def test_dir_name(self):
        """Test for when the topic_directory is not the expected name"""
        invalid_dir = os.path.join(os.getcwd(), 'check_arguments')
        valid_md = os.path.join(os.getcwd(), 'check_arguments', 'topic_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', invalid_dir, valid_md])
        self.assertEqual(None, topic_dir, "Problem with test for dir_name, topic_directory")
        self.assertEqual(['current_topic', 'merge_topic'], df.columns.tolist(), "Problem with test for dir_name, df columns")
        self.assertEqual(5, len(df.index), "Problem with test for dir_name, df row count")
        self.assertEqual([f"Provided topic_directory '{invalid_dir}' is not to the correspondence_by_topic folder."],
                         errors_list, "Problem with test for dir_name, errors_list")

    def test_dir_path(self):
        """Test for when the topic_directory is not a valid path"""
        invalid_dir = os.path.join(os.getcwd(), 'correspondence_by_topic')
        valid_md = os.path.join(os.getcwd(), 'check_arguments', 'topic_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', invalid_dir, valid_md])
        self.assertEqual(None, topic_dir, "Problem with test for dir_path, topic_directory")
        self.assertEqual(['current_topic', 'merge_topic'], df.columns.tolist(),
                         "Problem with test for dir_path, df columns")
        self.assertEqual(5, len(df.index), "Problem with test for dir_path, df row count")
        self.assertEqual([f"Provided topic_directory '{invalid_dir}' is not a valid path."],
                         errors_list, "Problem with test for dir_path, errors_list")

    def test_map_columns(self):
        """Test for when the topic_map does not have the expected columns"""
        valid_dir = os.path.join(os.getcwd(), 'check_arguments', 'correspondence_by_topic')
        invalid_md = os.path.join(os.getcwd(), 'check_arguments', 'error_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', valid_dir, invalid_md])
        self.assertEqual(valid_dir, topic_dir, "Problem with test for map_columns, topic_directory")
        self.assertEqual(None, df, "Problem with test for map_columns, df")
        self.assertEqual([f"Provided topic_map '{invalid_md}' does not have the expected columns, current_topic and merge_topic."],
                         errors_list, "Problem with test for map_columns, errors_list")

    def test_map_path(self):
        """Test for when the topic_map is not a valid path"""
        valid_dir = os.path.join(os.getcwd(), 'check_arguments', 'correspondence_by_topic')
        invalid_md = os.path.join(os.getcwd(), 'topic_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', valid_dir, invalid_md])
        self.assertEqual(valid_dir, topic_dir, "Problem with test for map_path, topic_directory")
        self.assertEqual(None, df, "Problem with test for map_path, df")
        self.assertEqual([f"Provided topic_map path '{invalid_md}' is not a valid path."],
                         errors_list, "Problem with test for map_path, errors_list")

    def test_both(self):
        """Test for when both arguments have an error"""
        invalid_dir = os.path.join(os.getcwd(), 'check_arguments')
        invalid_md = os.path.join(os.getcwd(), 'topic_map.csv')
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', invalid_dir, invalid_md])
        self.assertEqual(None, topic_dir, "Problem with test for both, topic_directory")
        self.assertEqual(None, df, "Problem with test for both, df")
        self.assertEqual([f"Provided topic_directory '{invalid_dir}' is not to the correspondence_by_topic folder.",
                          f"Provided topic_map path '{invalid_md}' is not a valid path."],
                         errors_list, "Problem with test for both, errors_list")

    def test_too_few(self):
        """Test for when fewer than the two required arguments provided"""
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', 'path'])
        self.assertEqual(None, topic_dir, "Problem with test for too_few, topic_directory")
        self.assertEqual(None, df, "Problem with test for too_few, df")
        self.assertEqual(["Incorrect number of arguments. Expected topic_directory and topic_map."], errors_list,
                         "Problem with test for too_few, errors_list")

    def test_too_many(self):
        """Test for when more than the two required arguments are provided"""
        topic_dir, df, errors_list = check_arguments(['topic_merge.py', 'path', 'csv', 'extra', 'extra'])
        self.assertEqual(None, topic_dir, "Problem with test for too_many, topic_directory")
        self.assertEqual(None, df, "Problem with test for too_many, df")
        self.assertEqual(["Incorrect number of arguments. Expected topic_directory and topic_map."], errors_list,
                         "Problem with test for too_many, errors_list")

if __name__ == '__main__':
    unittest.main()
