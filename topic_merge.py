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
import shutil
import sys


def check_arguments(arg_list):
    """Verify the two required arguments are present and valid"""

    # Initial variable values.
    topic_dir = None
    topic_df = None
    errors = []

    # Only check the argument values if the correct number are provided (script path + 2 required).
    if len(arg_list) == 3:

        # The first argument should be a valid path to "correspondence_by_topic".
        if os.path.exists(arg_list[1]):
            if os.path.basename(arg_list[1]) == 'correspondence_by_topic':
                topic_dir = arg_list[1]
            else:
                errors.append(f"Provided topic_directory '{arg_list[1]}' is not to the correspondence_by_topic folder.")
        else:
            errors.append(f"Provided topic_directory '{arg_list[1]}' is not a valid path.")

        # The second argument should be a valid path to a csv with columns current_topic and merge_topic.
        # If it is valid, returns the contents of the csv as a df.
        if os.path.exists(arg_list[2]):
            topic_csv = arg_list[2]
            topic_df = pd.read_csv(topic_csv, dtype=str)
            if not topic_df.columns.tolist() == ['current_topic', 'merge_topic']:
                topic_df = None
                errors.append(f"Provided topic_map '{arg_list[2]}' does not have the expected columns, "
                              f"current_topic and merge_topic.")
        else:
            errors.append(f"Provided topic_map path '{arg_list[2]}' is not a valid path.")
    else:
        errors.append("Incorrect number of arguments. Expected topic_directory and topic_map.")

    return topic_dir, topic_df, errors


def combine_metadata(topic_dir, topic, md_csvs):
    """Combine the metadata.csv for each topic to make one for the entire merged topic"""

    # Combines the metadata csvs into a single csv and keeps a running total of the number of rows for QC.
    dataframes = []
    df_rows = 0
    for md_csv in md_csvs:
        df = pd.read_csv(md_csv, dtype=str)
        dataframes.append(df)
        df_rows += len(df.index)
    combined_df = pd.concat(dataframes, ignore_index=True)
    combined_df.to_csv(os.path.join(topic_dir, 'tempformerge', f'{topic}_metadata.csv'), index=False)

    # Deletes the original metadata csvs if the combined csv has the expected number of rows.
    if len(combined_df.index) == df_rows:
        for md_csv in md_csvs:
            os.remove(md_csv)
    else:
        print("Did not delete original metadata csvs for", topic)
        print(f"Expected {df_rows} rows and combined metadata csv has {len(combined_df.index)} rows.")


def move_folders(topic_dir, df, topic):
    """Move all topic folders into a single merge (new) topic folder and return a list of metadata csv paths"""

    # Makes a temporary folder to add the topic folders to.
    # It cannot be named with the merge topic yet, since the merge topic may match one of the topic folder names.
    temp_path = os.path.join(topic_dir, 'tempformerge')
    os.mkdir(temp_path)

    # Moves the existing topic folders into the "tempformerge" folder
    # and makes a list of the paths for their metadata files for the next step.
    move_topics = df.loc[df['merge_topic'] == topic, 'current_topic'].tolist()
    md_csvs = []
    for move_topic in move_topics:
        try:
            shutil.move(os.path.join(topic_dir, move_topic), os.path.join(temp_path, move_topic))
            md_path = os.path.join(temp_path, move_topic, f'{move_topic}_metadata.csv')
            if os.path.exists(md_path):
                md_csvs.append(md_path)
            else:
                print("Unable to find metadata csv for topic", move_topic)
        except FileNotFoundError:
            print(f"Unable to move {move_topic} to {temp_path}. Check path length.")

    return md_csvs


if __name__ == '__main__':

    # Verifies script arguments and assigns to variables. Quits the script if there are errors.
    topic_directory, topic_map_df, errors_list = check_arguments(sys.argv)
    if len(errors_list) > 0:
        for error in errors_list:
            print(error)
        sys.exit(1)

    # Move topic folders into the merge (new) topic folders and combine the metadata.csv for each new topic.
    # The merge topic folder is first named tempformerge because it may duplicate the name of one of its topics.
    merge_topics = topic_map_df['merge_topic'].unique().tolist()
    for merge_topic in merge_topics:
        md_csv_list = move_folders(topic_directory, topic_map_df, merge_topic)
        combine_metadata(topic_directory, merge_topic, md_csv_list)
        os.rename(os.path.join(topic_directory, 'tempformerge'), os.path.join(topic_directory, merge_topic))
