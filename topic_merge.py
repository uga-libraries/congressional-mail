"""
Combine topic folders in the access copy by moving folders with office-assigned topics into a new topic folder
and combining their metadata.csv files to have one file for the new topic.

We combine topics to give our researchers less to request, such as the pro and con for a topic.

Prior to running the script, make a csv with two columns, current_topic and merge_topic.

Arguments (all required):
    topic_directory: path to the correspondence_by_topic folder made by the access mode of the script
    topic_map: path to the csv with the current and merge topics

Returns: None
"""
import os
import pandas as pd
import sys


if __name__ == '__main__':