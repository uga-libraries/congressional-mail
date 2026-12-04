"""
Script to automate workflows for an export in the CSS Archiving Format.
Required arguments: input_directory (path to the folder with the export) and script_mode.

Script modes
accession: produce usability reports; export not changed
appraisal: produce appraisal and restriction reports; export not changed
appraisal: delete letters due to appraisal; metadata not changed
access: make copy of metadata without metadata rows for appraisal and restrictions and columns for PII,
        make another copy of the redacted metadata split by calendar year,
        make a copy of incoming and outgoing correspondence in folders by topic,
        make the inventory for the finding aid
access_restart: start topics sorting where the script left off,
                make the inventory for the finding aid

For appraisal_delete and access modes, appraisal_delete_log.csv (made by appraisal_review mode) must be in the output directory.
For access mode, review_restrictions.csv (made by appraisal_review mode) must be in the output directory.
This allows the archivist to review and edit these documents without needing to update the script.

For access_restart mode, the access mode must have created topics_sort_metadata.csv and topics_sort_complete.txt.
If it didn't get that far, delete the outputs and run the access mode again.
Access mode needs to be restarted periodically because topic sorting takes multiple days
and is prone to the script breaking due to special characters and network restarts.

The finding aid inventory is not made until after topic sorting finishes,
so it will be made either the first time access runs or the last time access_restart runs.
"""
import csv
from datetime import date, datetime
import hashlib
import numpy as np
import os
import pandas as pd
from pathlib import Path
import re
import shutil
import sys
import time


def check_arguments(arg_list):
    """Verify the required script arguments are present and valid and get the path to the metadata file"""

    # Default values for the variables calculated by this function.
    input_dir = None
    md_path = None
    mode = None
    errors = []

    # Both arguments are missing (only the script path is present).
    if len(arg_list) == 1:
        errors.append("Missing required arguments, input_directory and script_mode")

    # At least the first argument is present.
    # Verifies it is a valid path, and if so that it contains the expected metadata file.
    if len(arg_list) > 1:
        if os.path.exists(arg_list[1]):
            input_dir = arg_list[1]
            if 'archiving_correspondence.dat' in os.listdir(input_dir):
                md_path = os.path.join(input_dir, 'archiving_correspondence.dat')
            elif 'archiving_CORRESPONDENCE.dat' in os.listdir(input_dir):
                md_path = os.path.join(input_dir, 'archiving_CORRESPONDENCE.dat')
            else:
                errors.append(f"No archiving_correspondence.dat file in the input_directory")
        else:
            errors.append(f"Provided input_directory '{arg_list[1]}' does not exist")

    # Only one required argument is present.
    if len(arg_list) == 2:
        errors.append("Missing one of the required arguments, input_directory or script_mode")

    # Both required arguments are present.
    # Verifies the second is one of the expected modes.
    if len(arg_list) > 2:
        if arg_list[2] in ('accession', 'appraisal_review', 'appraisal_delete', 'access', 'access_restart'):
            mode = arg_list[2]
        else:
            errors.append(f"Provided mode '{arg_list[2]}' is not one of the expected modes")

    # More than the expected two required arguments are present.
    if len(arg_list) > 3:
        errors.append("Provided more than the required arguments, input_directory and script_mode")

    return input_dir, md_path, mode, errors


def check_letter_matching(df, output_dir, input_dir):
    """Compare the files in the metadata to the files in the export,
    reformatting the metadata paths and making all characters lowercase, so they can match"""

    # Makes a list of paths for the letters in the documents folder within the input directory.
    # This way, the metadata file is not counted as missing.
    input_dir_paths = []
    for root, dirs, files in os.walk(os.path.join(input_dir, 'documents')):
        for file in files:
            file_path = os.path.join(root, file)
            file_path = file_path.lower()
            input_dir_paths.append(file_path)

    # Makes a list of paths for letters from constituents in the metadata,
    # updating the path to match how the directory is structured in the export.
    in_doc_df = df.dropna(subset=['in_document_name_split']).copy()
    in_doc_df['in_document_name_split'] = in_doc_df['in_document_name_split'].apply(update_path, input_dir=input_dir)
    in_doc_df['in_document_name_split'] = in_doc_df['in_document_name_split'].str.lower()
    in_doc_list = in_doc_df['in_document_name_split'].tolist()

    # Makes a list of paths for letters to constituents in the metadata,
    # updating the path to match how the directory is structured in the export.
    out_doc_df = df.dropna(subset=['out_document_name_split']).copy()
    out_doc_df['out_document_name_split'] = out_doc_df['out_document_name_split'].apply(update_path, input_dir=input_dir)
    out_doc_df['out_document_name_split'] = out_doc_df['out_document_name_split'].str.lower()
    out_doc_list = out_doc_df['out_document_name_split'].tolist()

    # Number of metadata rows without a file path.
    blank_in_doc = df['in_document_name_split'].isna().sum()
    blank_out_doc = df['out_document_name_split'].isna().sum()
    blank_total = blank_in_doc + blank_out_doc

    # Compares the combined list of file paths in the metadata to the export directory.
    metadata_paths = in_doc_list + out_doc_list
    metadata_only = list(set(metadata_paths) - set(input_dir_paths))
    directory_only = list(set(input_dir_paths) - set(metadata_paths))
    match = list(set(metadata_paths) & set(input_dir_paths))

    # Saves a summary of the results.
    metadata_total = len(metadata_only) + len(match) + blank_total
    with open(os.path.join(output_dir, 'usability_report_matching.csv'), 'w', newline='') as report:
        report_writer = csv.writer(report)
        report_writer.writerow(['Category', 'Row/File_Count', 'Row_Percent'])
        report_writer.writerow(['Match', len(match), f'{int(round(len(match)/metadata_total*100,0))}%'])
        report_writer.writerow(['Metadata_Only', len(metadata_only), f'{int(round(len(metadata_only)/metadata_total*100,0))}%'])
        report_writer.writerow(['Metadata_Blank', blank_total, f'{int(round(blank_total/metadata_total*100,0))}%']),
        report_writer.writerow(['Directory_Only', len(directory_only), 'n/a'])

    # Saves the paths that did not match to a log.
    with open(os.path.join(output_dir, 'usability_report_matching_details.csv'), 'w', newline='') as report:
        log_writer = csv.writer(report)
        log_writer.writerow(['Category', 'Path'])
        for path in metadata_only:
            log_writer.writerow(['Metadata Only', path])
        for path in directory_only:
            log_writer.writerow(['Directory Only', path])


def check_metadata_formatting(column, df, output_dir):
    """Return the number of rows that don't meet the expected formatting
    and save the rows to a csv"""

    # Dictionary of expected formatting patterns for each column.
    patterns = {'in_date': r'^\d{8}$',
                'out_date': r'^\d{8}$',
                'state': r'^[A-Z]\.?[A-Z]\.?$',
                'zip': r'^\d{5}(-\d{4})?(-X{4})?$'}

    # Makes a dataframe with all rows that do not match the expected formatting, excluding blanks.
    # If the column is missing from the dataframe or blank, it returns default text instead of a row count.
    try:
        match = df[column].str.contains(patterns[column], regex=True, na=False)
    except KeyError:
        return 'column_missing'
    except AttributeError:
        return 'column_blank'
    df_no_match = df[~match & df[column].notna()]

    # Saves the dataframe to a csv if there were any that did not match the expected formatting.
    no_match_count = len(df_no_match.index)
    if no_match_count > 0:
        df_no_match.to_csv(os.path.join(output_dir, f'metadata_formatting_errors_{column}.csv'), index=False)

    # Returns the number of rows that do not match the expected formatting, excluding blanks.
    return no_match_count


def check_metadata_formatting_multi(column, df, output_dir):
    """Return the number of rows that don't meet the expected formatting when more than one format is permitted
    and save the rows to a csv"""

    # Makes a dataframe with all rows that do not match any of the expected formatting, excluding blanks.
    # If the column is missing from the dataframe or blank, it returns default text instead of a row count.
    try:
        match_blob = df[column].str.contains(r'^..\\documents\\BlobExport\\', regex=True, na=False)
        match_dos = df[column].str.contains(r'^\\\\[a-z]+-[a-z]+\\dos\\public', regex=True, na=False)
        match_e = df[column].str.contains(r'^e:\\emailobj', regex=True, na=False)
    except KeyError:
        return 'column_missing'
    except AttributeError:
        return 'column_blank'
    df_no_match = df[~(match_blob | match_dos | match_e) & df[column].notna()]

    # Saves the dataframe to a csv if there were any that did not match the expected formatting.
    no_match_count = len(df_no_match.index)
    if no_match_count > 0:
        df_no_match.to_csv(os.path.join(output_dir, f'metadata_formatting_errors_{column}.csv'), index=False)

    # Returns the number of rows that do not match the expected formatting, excluding blanks.
    return no_match_count


def check_metadata_usability(df, output_dir):
    """Test the usability of the metadata: columns present, number of blanks, and formatting errors"""

    # Tests if all expected columns are present and if there are any unexpected columns.
    column_names = df.columns.tolist()
    expected = ['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                'in_document_name_split', 'out_document_name_split']
    columns_dict = dict.fromkeys(expected)
    match = list(set(expected).intersection(column_names))
    for column in match:
        columns_dict[column] = True
    missing = list(set(expected) - set(column_names))
    for column in missing:
        columns_dict[column] = False
    extra = list(set(column_names) - set(expected))
    for column in extra:
        columns_dict[column] = 'Error: unexpected column'
    columns_present = pd.Series(data=columns_dict, index=list(columns_dict.keys()))

    # Calculates the number of blank cells in each column.
    blank_count = df.isna().sum()

    # Calculates the percentage of blank cells in each column.
    total_rows = len(df.index)
    blank_percent = round((blank_count / total_rows) * 100, 2)

    # Calculates the number of cells with formatting errors in each column with predictable formatting
    # and also saves those rows to a csv.
    state_mismatch = check_metadata_formatting('state', df, output_dir)
    zip_mismatch = check_metadata_formatting('zip', df, output_dir)
    in_date_mismatch = check_metadata_formatting('in_date', df, output_dir)
    in_doc_mismatch = check_metadata_formatting_multi('in_document_name_split', df, output_dir)
    out_date_mismatch = check_metadata_formatting('out_date', df, output_dir)
    out_doc_mismatch = check_metadata_formatting_multi('out_document_name_split', df, output_dir)

    # Combines the number of formatting errors for the checked columns into a series, for adding to the report.
    # Other columns have "uncheckable", even if the column is missing from the export.
    formatting = pd.Series(data=['uncheckable', 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable',
                                 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable',
                                 'uncheckable', 'uncheckable', 'uncheckable', state_mismatch, zip_mismatch,
                                 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable', in_date_mismatch,
                                 'uncheckable', 'uncheckable', 'see in_document_name_split', 'uncheckable',
                                 'uncheckable', 'uncheckable', 'uncheckable', out_date_mismatch, 'uncheckable',
                                 'uncheckable', 'see out_document_name_split', 'uncheckable',
                                 in_doc_mismatch, out_doc_mismatch], index=expected)

    # Combines the data about each column into a dataframe and saves as a CSV.
    columns_df = pd.concat([columns_present, blank_count, blank_percent, formatting], axis=1)
    columns_df.columns = ['Present', 'Blank_Count', 'Blank_Percent', 'Formatting_Errors']
    columns_df.to_csv(os.path.join(output_dir, 'usability_report_metadata.csv'), index=True, index_label='Column_Name')


def delete_appraisal_letters(input_dir, output_dir, df_appraisal):
    """Deletes letters received from constituents and individual letters sent back by the office
    because they are one of the types of letters not retained for appraisal reasons"""

    # Creates a file deletion log, with a header row.
    log_path = os.path.join(output_dir, f"file_deletion_log_{date.today().strftime('%Y-%m-%d')}.csv")
    file_deletion_log(log_path, None, 'header')

    # Deletes letters in df_appraisal if they are in the export.
    # The letter path has to be reformatted to match the actual export, and an error is logged if it is a new pattern.
    df_appraisal = df_appraisal.astype(str)
    for row in df_appraisal.itertuples():
        # Deletes all letters received from constituents.
        name = row.in_document_name_split
        if name != '' and name != 'nan':
            file_path = update_path(name, input_dir)
            if file_path == 'error_new':
                file_deletion_log(log_path, name, 'Cannot determine file path: new path pattern in metadata')
            else:
                try:
                    file_deletion_log(log_path, file_path, row.Appraisal_Category)
                    os.remove(file_path)
                except FileNotFoundError:
                    file_deletion_log(log_path, file_path, 'Cannot delete: FileNotFoundError')

        # Deletes individual letters, not form letters, sent to constituents.
        name = row.out_document_name_split
        if name != '' and name != 'nan' and 'form' not in name:
            file_path = update_path(name, input_dir)
            if file_path == 'error_new':
                file_deletion_log(log_path, name, 'Cannot determine file path: new path pattern in metadata')
            # Only delete if it is a file. Sometimes, out_document_name_split has the path to a folder instead.
            else:
                if os.path.isfile(file_path):
                    file_deletion_log(log_path, file_path, row.Appraisal_Category)
                    os.remove(file_path)
                elif not os.path.exists(file_path):
                    file_deletion_log(log_path, file_path, 'Cannot delete: FileNotFoundError')


def df_search(df, keywords_list, category):
    """Returns a df with all rows that contain any of the keywords indicating this category of appraisal"""

    # Columns to search, which are the ones that reasonably might indicate appraisal.
    columns_list = ['in_topic', 'in_document_name', 'in_fillin', 'in_text',
                    'out_topic', 'out_document_name', 'out_fillin', 'out_text']

    # Makes a dataframe with any row containing one of the keywords in at least one of the columns searched.
    # Keyword matches are case-insensitive and will not match blanks.
    keywords = '|'.join(keywords_list)
    match = df[columns_list].astype(str).agg('|'.join, axis=1).str.contains(keywords, case=False, na=False)
    df_match = df[match].copy()

    # Adds a column with the appraisal category.
    df_match['Appraisal_Category'] = category

    # Makes a second df without the matches.
    # This is used to skip matched rows when doing additional searches, like for the check_df.
    df_no_match = df[~match].copy()

    return df_match, df_no_match


def df_search_exact(df, keywords_list, category):
    """Returns a df with all rows that exactly match any of the keywords indicating this category of appraisal"""

    # Columns to search, which are the ones that reasonably might indicate appraisal.
    columns_list = ['in_type', 'in_topic', 'in_document_name', 'in_fillin', 'in_text',
                    'out_type', 'out_topic', 'out_document_name', 'out_fillin', 'out_text']

    # Makes a dataframe with any row that only contains one of the keywords, including matching case,
    # in at least one of the columns searched.
    match = df[columns_list].isin(keywords_list).any(axis=1)
    df_match = df[match].copy()

    # Adds a column with the appraisal category.
    df_match['Appraisal_Category'] = category

    # Makes a second df without the matches.
    # This is used to skip matched rows when doing additional searches, like for the check_df.
    df_no_match = df[~match].copy()

    return df_match, df_no_match


def file_deletion_log(log_path, file_path, note):
    """Make or update the file deletion log, so data is saved as soon as a file is deleted
    Data included follows https://github.com/uga-libraries/accessioning-scripts/blob/main/technical-appraisal-logs.py
    This is used by the scripts for other export types as well"""

    # Makes a new log with a header row.
    # If a file already exists with this name, it will be overwritten.
    if note == 'header':
        with open(log_path, 'w', newline='') as log:
            log_writer = csv.writer(log)
            log_writer.writerow(['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'])

    # Adds a row for a file with errors (cannot calculate file path or file is not found) to an existing log.
    elif note.startswith('Cannot'):
        with open(log_path, 'a', newline='') as log:
            log_writer = csv.writer(log)
            log_writer.writerow([file_path, None, None, None, None, note])

    # Adds a row for a file that can be deleted to an existing log.
    else:
        size_kb = round(int(os.path.getsize(file_path))/1000, 1)
        date_c = datetime.strptime(time.ctime(os.path.getctime(file_path)), '%a %b %d %H:%M:%S %Y').strftime('%Y-%m-%d')
        with open(file_path, 'rb') as f:
            file_data = f.read()
        md5 = hashlib.md5(file_data).hexdigest().upper()
        date_d = date.today().strftime('%Y-%m-%d')
        with open(log_path, 'a', newline='') as log:
            log_writer = csv.writer(log)
            log_writer.writerow([file_path, size_kb, date_c, date_d, md5, note])


def find_academy_rows(df):
    """Find metadata rows with keywords that indicate they might be academy applications
    and return as two dfs, one with more certainty (df_academy) and one with less (df_academy_check)"""

    # Makes df with more certainty.
    keywords_list = ['academy']
    df_academy, df_unmatched = df_search(df, keywords_list, 'Academy_Application')

    # Makes df with less certainty, only searching rows that are not in df_academy, to look for new keywords.
    check_list = ['acad']
    df_academy_check, df_unmatched = df_search(df_unmatched, check_list, 'Academy_Application')

    return df_academy, df_academy_check


def find_appraisal_rows(df, output_dir):
    """Find metadata rows for all the categories for appraisal and save to csvs"""

    # Call the functions for each appraisal category.
    df_academy, df_academy_check = find_academy_rows(df)
    df_casework, df_casework_check = find_casework_rows(df)
    df_job, df_job_check = find_job_rows(df)
    df_recommendation, df_recommendation_check = find_recommendation_rows(df)
    df_routine = find_routine_office_rows(df)

    # Makes a log with rows to check to refine appraisal decisions. These were not marked for appraisal
    # but have a simple keyword (e.g., case) that could be new indicators for appraisal.
    # Rows that fit more than one appraisal category are repeated.
    df_check = pd.concat([df_academy_check, df_casework_check, df_job_check, df_recommendation_check],
                         axis=0, ignore_index=True)
    df_check.to_csv(os.path.join(output_dir, 'appraisal_check_log.csv'), index=False)

    # Makes a single dataframe with all rows that indicate appraisal
    # and also saves to a log for review for any that are not correct identifications.
    # Rows that fit more than one appraisal category are combined.
    df_appraisal = pd.concat([df_academy, df_casework, df_job, df_recommendation, df_routine], axis=0, ignore_index=True)
    df_appraisal = df_appraisal.astype(str)
    df_appraisal = df_appraisal.groupby([col for col in df_appraisal.columns if col != 'Appraisal_Category'])['Appraisal_Category'].apply(lambda x: '|'.join(map(str, x))).reset_index()
    df_appraisal.to_csv(os.path.join(output_dir, 'appraisal_delete_log.csv'), index=False)


def find_casework_rows(df):
    """Find metadata rows with keywords that indicate they might be casework
    and return as a two dfs, one with more certain (df_casework) and one with less (df_casework_check)"""

    # Makes df with more certainty, combining exact column matches and partial matches.
    exact_list = ['CASE', 'Case', 'case', 'CASE!', 'Case!', 'case!']
    df_casework_exact, df_unmatched = df_search_exact(df, exact_list, 'Casework')

    keywords_list = ['added to case', 'already open', 'case closed', 'case file', 'case for', 'case has', 'case issue',
                     'case open', 'case work', 'casework', 'closed case', 'forwarded to me', 'initialssacase',
                     'open case', 'open sixth district cases', 'prison case', 'started case']
    df_casework_partial, df_unmatched = df_search(df_unmatched, keywords_list, 'Casework')

    df_casework = pd.concat([df_casework_exact, df_casework_partial], ignore_index=True)

    # Makes df with less certainty, only searching rows that are not in df_casework, to look for new keywords.
    check_list = ['case', 'issue']
    df_casework_check, df_unmatched = df_search(df_unmatched, check_list, 'Casework')

    return df_casework, df_casework_check


def find_job_rows(df):
    """Find metadata rows with keywords that indicate they might be job applications
    and return as a two dfs, one with more certain (df_job) and one with less (df_job_check)"""

    # Makes df with more certainty.
    keywords_list = ['intern ', 'internship', 'interview', 'job app', 'job request', 'job.doc', 'jobapp', 'resume']
    df_job, df_unmatched = df_search(df, keywords_list, 'Job_Application')

    # Makes df with less certainty, only searching rows that are not in df_job, to look for new keywords.
    # Note: intern is not in both lists. The keywords above has a trailing space to avoid false positives like internet.
    check_list = ['application', 'hire', 'intern', 'job']
    df_job_check, df_unmatched = df_search(df_unmatched, check_list, 'Job_Application')

    return df_job, df_job_check


def find_recommendation_rows(df):
    """Find metadata rows with keywords that indicate they might be recommendations
    and return as two dfs, one with more certainty (df_recommendation) and one with less (df_recommendation_check)"""

    # Makes df with more certainty.
    keywords_list = ['intern rec', 'page rec', 'rec for', 'recommendation']
    df_recommendation, df_unmatched = df_search(df, keywords_list, 'Recommendation')

    # Makes df with less certainty, only searching rows that are not in df_recommendation, to look for new keywords.
    check_list = ['rec']
    df_recommendation_check, df_unmatched = df_search(df_unmatched, check_list, 'Recommendation')

    return df_recommendation, df_recommendation_check


def find_routine_office_rows(df):
    """Find metadata rows with topics that indicate they are routine office transactions
    and return as a df"""

    # Topics list: updated for every export based on the topics_report.csv
    # Because it is an exact match, include every delimited pairing, if applicable.
    # TODO: update topics list for each export
    # topics_list = []
    topics_list = ['Flag Request', 'congrats^scouts']  # for unit tests

    # Makes df where either topic column exactly matches one of the items in the topics_list.
    match = df[['in_topic', 'out_topic']].isin(topics_list).any(axis=1)
    df_routine = df[match].copy()

    # Adds a column with the appraisal category.
    df_routine['Appraisal_Category'] = 'Routine_Office'

    return df_routine


def make_finding_aid_inventory(output_dir):
    """Make a CSV with most of the information needed for the finding aid."""

    # Starts a csv for the inventory, including a header and consistent hierarchical levels for constituent mail.
    with open(os.path.join(output_dir, 'finding_aid_inventory.csv'), 'w', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['title', 'hierarchical relationship', 'description level', 'publish', 'restrictions apply',
                         'date begin', 'date end', 'date type', 'date expression', 'extent portion', 'extent number',
                         'extent type', 'container instance type', 'top container type', 'top container', 'barcode'])
        writer.writerow(['Constituent Mail Export [electronic files]', '1', 'series', 'True',
                         '', '', '', '', '', '', '', '', '', '', '', ''])
        writer.writerow(['Correspondence by Topic [electronic files]', '2', 'file', 'True',
                         '', '', '', '', '', '', '', '', '', '', '', ''])

    # Calculates the inventory information for every topic folder.
    id_sequential = 1
    topics_dir = os.path.join(output_dir, 'correspondence_by_topic')
    for topic in os.listdir(topics_dir):

        # Forms the title.
        title = topic + ' [electronic files]'

        # Gets the dates from "in_date" column from this topic's metadata.csv (formatted YYYYMMDD)
        # and calculates the earliest and latest year.
        # Years are converted to integers to remove the .0 added when there is a blank in the date column.
        # Assigns a default if the file isn't found, which can happen due to path lengths.
        try:
            topic_csv = os.path.join(topics_dir, topic, f'{topic}_metadata.csv')
            df = pd.read_csv(topic_csv, dtype=str)
            df['year'] = df['in_date'].astype(str).str[:4]
            df['year_num'] = pd.to_numeric(df['year'], errors='coerce')
            start_year = int(df['year_num'].min())
            end_year = int(df['year_num'].max())
        except FileNotFoundError:
            start_year = 'unknown'
            end_year = 'unknown'

        # Calculates the type and date expression based on the begin and end date.
        if start_year == 'unknown':
            date_type = 'unknown'
            date_expression = 'unknown'
        else:
            if start_year == end_year:
                end_year = ''
                date_type = 'single'
                date_expression = ''
            else:
                date_type = 'inclusive'
                date_expression = f'{start_year}-{end_year}'

        # Gets the size of the topics folder and converts to GB,
        # rounding to 3 decimal places or the minimum number to not be 0.
        # Assigns a default if the file isn't found, which can happen due to path lengths.
        try:
            topic_bytes = 0
            for root, dirs, files in os.walk(os.path.join(topics_dir, topic)):
                for file in files:
                    topic_bytes += os.path.getsize(os.path.join(root, file))
            extent = topic_bytes / 1000000000
            rounder = 3
            extent_number = round(extent, rounder)
            while extent_number == 0.0:
                rounder += 1
                extent_number = round(extent, rounder)
        except FileNotFoundError:
            extent_number = 'could_not_calculate'

        # Calculates the barcode (access id number) and top container (ER barcode),
        # with a placeholder for the collection id that needs to be updated before importing into ArchivesSpace.
        barcode = f'collid-access-{id_sequential:06d}'
        top_container = f'ER {barcode}'
        id_sequential += 1

        # Saves the information for this topic to the inventory, including supplying default values.
        with open(os.path.join(output_dir, 'finding_aid_inventory.csv'), 'a', newline='') as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow([title, '3', 'file', 'True', '', start_year, end_year, date_type, date_expression,
                             'Whole', extent_number, 'gigabyte(s)', 'electronic_records', 'electronic_records',
                             top_container, barcode])

    # Adds information for the other three folders included in every export.
    # Anything with TBD needs to be calculated manually.
    with open(os.path.join(output_dir, 'finding_aid_inventory.csv'), 'a', newline='') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['Correspondence Metadata [electronic files]', '2', 'file', 'True', '', 'TBD', 'TBD', 'TBD',
                         'TBD', 'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                         f'ER collid-access-{id_sequential:06d}', f'collid-access-{id_sequential:06d}'])
        writer.writerow(['Form Letters [electronic files]', '2', 'file', 'True', '', 'TBD', 'TBD', 'TBD', 'TBD',
                         'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records',
                         f'ER collid-access-{id_sequential + 1:06d}', f'collid-access-{id_sequential + 1:06d}'])
        writer.writerow(['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD', 'TBD', 'TBD',
                         'Whole', 'TBD', 'gigabyte(s)', 'electronic_records', 'electronic_records', 'TBD', 'TBD'])


def qc_redacted_metadata(output_dir, year_dict):
    """Make a report checking the contents of the full and by_year redacted metadata
    for when the files are too big to easily open and review"""

    # Paths to the redacted metadata to be checked within the output directory.
    redacted_full = os.path.join(output_dir, 'archiving_correspondence_redacted.csv')
    redacted_by_year = os.path.join(output_dir, 'correspondence_metadata_by_year')

    # Expected columns for this export type.
    expected_columns = ['city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                        'in_topic', 'in_document_name', 'out_id', 'out_type', 'out_method', 'out_date',
                        'out_topic', 'out_document_name']

    # Starts a log for results
    log_path = os.path.join(output_dir, 'redacted_metadata_qc.csv')
    with open(log_path, 'w', newline='') as log:
        writer = csv.writer(log)
        writer.writerow(['Year', 'Columns_Correct', 'Rows_Expected', 'Rows_Present', 'Rows_Correct'])

        # Logs the results for the full redacted metadata file.
        full_df = pd.read_csv(redacted_full, dtype=str)
        writer.writerow(['Full', full_df.columns.to_list() == expected_columns, 'n/a', len(full_df.index), 'n/a'])

        # Logs the results for each of the by year redacted metadata files,
        # including if the number of rows matches what is expected based on the year count dictionary
        # (from full redacted metadata).
        years_checked = []
        for year_csv in os.listdir(redacted_by_year):
            year_df = pd.read_csv(os.path.join(redacted_by_year, year_csv), dtype=str)
            year = year_csv[:-4]
            years_checked.append(year)
            try:
                expected_rows = year_dict[year]
            except KeyError:
                expected_rows = 0
            actual_rows = len(year_df.index)
            writer.writerow([year, year_df.columns.to_list() == expected_columns,
                             expected_rows, actual_rows, expected_rows == actual_rows])

        # Checks for any years that are only in the year count dictionary, and logs if any.
        years_expected = list(year_dict.keys())
        years_dict_only = [year for year in years_expected if year not in years_checked]
        if len(years_dict_only) > 0:
            for year in years_dict_only:
                writer.writerow([year, 'No by year csv made', year_dict[year], 0, False])


def read_csv(path):
    """Read a CSV produced by a previous mode of this script into a dataframe"""
    try:
        df = pd.read_csv(path, dtype=str, on_bad_lines='warn')
        return df
    except FileNotFoundError:
        raise FileNotFoundError


def read_metadata(path):
    """Read the metadata file into a dataframe"""
    try:
        df = pd.read_csv(path, delimiter='\t', dtype=str, on_bad_lines='warn')
    except UnicodeDecodeError:
        print("\nUnicodeDecodeError when trying to read the metadata file.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df = pd.read_csv(path, delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn')

    # Removes blank rows, which are present in some of the data exports.
    df.dropna(how='all', inplace=True)

    # Splits rows with multiple documents (in and/or out) so they can be matched to the files in the export.
    # The rest of the row is repeated for each in/out document combination.
    # The split columns are only temporary, for use by the script to match paths to the export,
    # and only the original columns with the delimiter are in access outputs to show the relationships between docs.
    df['in_document_name_split'] = df['in_document_name'].str.split(r'^')
    df = df.explode('in_document_name_split')
    df['out_document_name_split'] = df['out_document_name'].str.split(r'^')
    df = df.explode('out_document_name_split')

    return df


def remove_appraisal_rows(df, df_appraisal):
    """Remove metadata rows for letters deleted during appraisal and return the updated df"""

    # Makes an updated dataframe with just rows in df that are not in df_appraisal.
    df_merge = df.merge(df_appraisal, how='left', indicator=True)
    df_update = df_merge[df_merge['_merge'] == 'left_only'].drop(columns=['_merge', 'Appraisal_Category'])

    return df_update


def remove_pii(df):
    """Remove columns with personally identifiable information (name and address) if they are present"""

    # List of column names to remove because they include constituent names or addresses.
    remove = ['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org',
              'addr1', 'addr2', 'addr3', 'addr4', 'in_text', 'in_fillin', 'out_text', 'out_fillin']

    # Removes every column on the remove list from the dataframe, if they are present.
    # Nothing happens, due to errors="ignore", if any are not present.
    df = df.drop(remove, axis=1, errors='ignore')
    
    return df


def remove_restricted_rows(df, df_restrict):
    """Remove metadata rows for restricted letters (in preservation but not access copy) and return the updated df"""

    # Columns for individual topics when there is a delimiter are removed, so the row matches exactly,
    # and duplicate rows from splitting rows based on the delimiters for the review are also removed.
    df_restrict = df_restrict.drop(columns=['in_topic_split', 'out_topic_split'])
    df_restrict = df_restrict.drop_duplicates()

    # Makes an updated dataframe with just rows in df that are not in df_restrict.
    df_merge = df.merge(df_restrict, how='left', indicator=True)
    df_update = df_merge[df_merge['_merge'] == 'left_only'].drop(columns=['_merge'])

    return df_update


def restriction_report(df, output_dir):
    """Make report of any row with topics that require restriction if they are about individuals' situations"""

    # Make a copy of the df repeating any rows with delimited topics, one row per topic, for more accurate matches.
    # The original topic columns are retained so it can be matched to md_df for making the redacted access copy.
    df_restrict = df.copy()
    df_restrict['in_topic_split'] = df_restrict['in_topic'].str.split(r'^')
    df_restrict = df_restrict.explode('in_topic_split')
    df_restrict['out_topic_split'] = df_restrict['out_topic'].str.split(r'^')
    df_restrict = df_restrict.explode('out_topic_split')

    # List of topics (adjust based on topics_report.csv from accession mode of this script)
    # TODO: update restrict_list for each export
    restrict_list = ['children\'s issues (social issues)', 'civil rights', 'citizen', 'citizenship', 'court',
                     'crime', 'criminal justice', 'health', 'immigrant', 'immigration', 'judicial issues',
                     'migrant', 'refugee', 'social security', 'taxes', 'veterans']

    # Use the code below to temporarily add terms to the restrict_list for a specific export.
    # restrict_list.extend(['add', 'temporary', 'terms', 'here', 'in', 'lowercase'])

    # Save the subset of the df where the topic matches any term in the restrict list to the output directory.
    # The match is case-insensitive.
    # No report is made if no topics are present.
    report_df = df_restrict[df_restrict['in_topic_split'].str.lower().isin(restrict_list) |
                            df_restrict['out_topic_split'].str.lower().isin(restrict_list)]
    if len(report_df.index) > 0:
        report_df.to_csv(os.path.join(output_dir, 'restriction_review.csv'), index=False)


def save_redacted_metadata(df, output_dir):
    """Save the entire df of redacted metadata to a csv, and one csv per year, after cleanup"""

    # Makes a copy of the dataframe to edit, so the original dataframe retains the split columns for topic sort.
    df_redact = df.copy()

    # Removes temporary columns used for the analysis.
    df_redact.drop(['in_document_name_split', 'out_document_name_split'], axis=1, inplace=True)

    # Removes duplicate rows, where the only differences had been from the temporary columns.
    df_redact.drop_duplicates(inplace=True)

    # Saves the CSV.
    df_redact.to_csv(os.path.join(output_dir, 'archiving_correspondence_redacted.csv'), index=False)

    # Saves the same information as one CSV per year.
    split_year(df_redact, output_dir)


def split_year(df, output_dir):
    """Make one metadata CSV per calendar year for smaller amount of data to review"""

    # Makes a folder for all the CSVs.
    year_dir = os.path.join(output_dir, 'correspondence_metadata_by_year')
    os.mkdir(year_dir)

    # Makes a column with the year, which uses in_date if any, then out_date if any, and then "undated".
    # If a column has date information, it is formatted YYYYMMDD.
    df['use_in_date'] = pd.to_numeric(df['in_date'], errors='coerce').notna()
    df['use_out_date'] = (df['use_in_date'] == False) & (pd.to_numeric(df['out_date'], errors='coerce').notna())
    df['year'] = 'undated'
    df.loc[df['use_in_date'] == True, 'year'] = df['in_date'].astype(str).str[:4]
    df.loc[df['use_out_date'] == True, 'year'] = df['out_date'].astype(str).str[:4]

    # Saves the rows for each year to a separate CSV.
    # The columns used to calculate year are first removed, so the metadata CSVs only have the original columns.
    for year, year_df in df.groupby('year'):
        year_df = year_df.drop(['use_in_date', 'use_out_date', 'year'], axis=1)
        year_df.to_csv(os.path.join(year_dir, f'{year}.csv'), index=False)

    # Makes a report checking the redacted metadata while the year information is still in the df.
    year_dict = df['year'].value_counts().to_dict()
    qc_redacted_metadata(output_dir, year_dict)

    # Removes the year rows from the primary df, so it isn't present for the last step (sort by topic).
    df.drop(['use_in_date', 'use_out_date', 'year'], axis=1, inplace=True)


def topics_report(df, output_dir):
    """Make a report with the frequency of each topic"""

    # Replace blanks with BLANK so that it is counted as a topic.
    df['in_topic'] = df['in_topic'].fillna('BLANK')
    df['out_topic'] = df['out_topic'].fillna('BLANK')

    # Get a count for each topic in each topic column.
    in_topic_counts = df['in_topic'].value_counts().reset_index()
    in_topic_counts.columns = ['Topic', 'In_Topic_Count']
    out_topic_counts = df['out_topic'].value_counts().reset_index()
    out_topic_counts.columns = ['Topic', 'Out_Topic_Count']

    # Combines the counts into a single dataframe, with 0 instead of NaN.
    df_counts = in_topic_counts.merge(out_topic_counts, how='outer', on='Topic')
    df_counts = df_counts.fillna(0)
    df_counts['In_Topic_Count'] = df_counts['In_Topic_Count'].astype(int)
    df_counts['Out_Topic_Count'] = df_counts['Out_Topic_Count'].astype(int)

    # Adds a totals column to the dataframe.
    df_counts['Total'] = df_counts['In_Topic_Count'] + df_counts['Out_Topic_Count']

    # Save to a CSV.
    df_counts.to_csv(os.path.join(output_dir, 'topics_report.csv'), index=False)


def topics_sort(df, input_dir, output_dir, restart=False):
    """Sort copy of all correspondence into folders by topic,
    with the option to restart from where a previous sort left off."""

    # Set up for topic sort varies depending on if this is the first time or a restart.
    # The first time, it updates md_df to df_topics and makes a folder for the sorted files.
    # During restarts, the parameter df is ready to be df_topics and an additional file of topics to skip is read.
    if not restart:
        df_topics = topics_sort_df(df, output_dir)
        os.mkdir(os.path.join(output_dir, 'correspondence_by_topic'))
        skip_list = ['nan']
    else:
        df_topics = df.copy()
        skip_df = pd.read_csv(os.path.join(output_dir, 'topics_sort_complete.txt'), header=None)
        skip_list = skip_df[0].tolist() + ['nan']

    # Sorts a copy of all correspondence by topic.
    topic_list = np.unique(df_topics[['in_topic_split', 'out_topic_split']].values).tolist()
    for topic in topic_list:

        # Skip blanks and any topics already done if this is a restart..
        # The topic folder may not be in correspondence_by_topic if all files were missing.
        if topic in skip_list:
            continue

        # Makes folder and metadata df for this topic.
        # The metadata is updated with if the documents are found and eventually saved to the topic folder.
        # The topic has to be normalized to be used for a folder and file name.
        topic_norm = topics_sort_normalize(topic)
        topic_path = os.path.join(output_dir, 'correspondence_by_topic', topic_norm)
        if not os.path.exists(topic_path):
            os.mkdir(topic_path)
        df_topic = df_topics[(df_topics['in_topic_split'] == topic) | (df_topics['out_topic_split'] == topic)].copy()

        # Saves the topic and number of unique files to a log for QC of the number moved.
        # Also prints the information to track progress and if the script appears to be stuck.
        file_count = df_topic['in_document_name_split'].nunique() + df_topic['out_document_name_split'].nunique()
        with open(os.path.join(output_dir, 'topics_sort_expected_file_count.csv'), 'a') as count_log:
            log_writer = csv.writer(count_log)
            log_writer.writerow([topic_norm, file_count])
        print(f"Starting topic {topic}, which has {file_count} unique document paths in the df")

        # Copies all letters to this topic folder, maintaining all subfolders.
        # Updates df_topic with a column for if the letter was in the export and makes a log of missing letters.
        df_topic = topics_sort_files(df_topic, 'in_document_name_split', input_dir, output_dir, topic_path)
        df_topic = topics_sort_files(df_topic, 'out_document_name_split', input_dir, output_dir, topic_path)

        # Cleans up and saves the metadata for this topic.
        topics_sort_save_metadata(df_topic, topic_path, topic_norm)

        # Saves the original (not normalized) version of the topic to a log for if topic sorting needs to be restarted.
        with open(os.path.join(output_dir, 'topics_sort_complete.txt'), 'a') as file:
            file.write(topic + '\n')

    # Deletes empty folders at any level, including folders that only contain empty folders.
    topics_sort_delete_empty(os.path.join(output_dir, 'correspondence_by_topic'))


def topics_sort_delete_empty(topic_dir):
    """Delete empty folders within correspondence_by_topic, including folders that only contain empty folders"""
    print("\nDeleting empty folders at all levels")
    for root, dirs, files in os.walk(topic_dir, topdown=False):
        for dir_name in dirs:
            dir_path = os.path.join(root, dir_name)
            if not os.listdir(dir_path):
                os.rmdir(dir_path)


def topics_sort_df(df, output_dir):
    """Update dataframe to split up multiple topics for in_topic and out_topic and add columns for missing docs
    and save to a CSV in case topic sorting needs to be restarted to save time"""

    # If there is more than one in_topic in a row (divided by ^),
    # splits them each to their own row, repeating the rest of the information for each row,
    # including retaining the original topic column with multiple terms.
    df['in_topic_split'] = df['in_topic'].astype(str).str.split(r'^')
    df = df.explode('in_topic_split')

    # If there is more than one out_topic in a row (divided by ^),
    # splits them each to their own row, repeating the rest of the information for each row,
    # including retaining the original topic column with multiple terms.
    df['out_topic_split'] = df['out_topic'].astype(str).str.split(r'^')
    df = df.explode('out_topic_split')

    # Add columns for when the files are sorted to indicate if the file was present in the export or not.
    # Assigning a default value of TBD, which will be replaced with a Boolean after sorting.
    df.insert(10, 'in_document_name_present', 'TBD', True)
    df.insert(17, 'out_document_name_present', 'TBD', True)

    # Reorder columns by moving each document_name_split after document_name,
    # so the "present" column makes more sense when saving the metadata to a CSV when document_name is delimited.
    columns_list = list(df.columns)
    columns_list.remove('in_document_name_split')
    insert_in = columns_list.index('in_document_name') + 1
    columns_list.insert(insert_in, 'in_document_name_split')
    columns_list.remove('out_document_name_split')
    insert_out = columns_list.index('out_document_name') + 1
    columns_list.insert(insert_out, 'out_document_name_split')
    df = df[columns_list]

    # Save the df to the output_directory to use if topic sorting needs to be restarted.
    df.to_csv(os.path.join(output_dir, 'topics_sort_metadata.csv'), index=False)

    return df


def topics_sort_files(df, column, input_dir, output_dir, folder_path):
    """Copy all documents to a topic folder, update df for if each document was found and log if missing"""

    # Gets a list of unique documents from the specified document column (in or out), excluding blanks, to copy.
    doc_list = df[column].dropna().unique().tolist()
    for doc in doc_list:

        # Gets the path for the current doc location by updating the path from the metadata.
        doc_current_path = update_path(doc, input_dir)

        # If the current path isn't an error (which would break the script trying to calculate the relative path),
        # or an entire folder (just want to get files, and can't test with os because it may not exist),
        # gets the path for the subfolder for where the doc will be saved and makes the folder if it doesn't exist.
        # The path replicates all original subfolders within the export.
        # If it is an error, it will be logged in the next step when the path doesn't exist.
        if doc_current_path == 'error_new' or '.' not in doc_current_path:
            subfolder_path = 'error'
        else:
            doc_relative_path = Path(doc_current_path).relative_to(os.path.join(input_dir, 'documents'))
            subfolder_path = os.path.join(folder_path, os.path.dirname(doc_relative_path))
            if not os.path.exists(subfolder_path):
                os.makedirs(subfolder_path)

        # Copies the doc to the topic folder and updates the df with if it was found.
        # If the doc is not in the expected location, or is a folder (PermissionError), logs it instead.
        # It is common to have docs in the metadata but not in the input directory.
        doc_name = doc.split('\\')[-1]
        doc_new_path = os.path.join(subfolder_path, doc_name)
        try:
            shutil.copy2(doc_current_path, doc_new_path)
            df.loc[df[column] == doc, column.replace('_split', '_present')] = True
        except (FileNotFoundError, PermissionError):
            df.loc[df[column] == doc, column.replace('_split', '_present')] = False
            with open(os.path.join(output_dir, 'topics_sort_file_move_errors.csv'), 'a', newline='') as log:
                log_writer = csv.writer(log)
                topic = folder_path.split('\\')[-1]
                log_writer.writerow([topic, doc])

    return df


def topics_sort_normalize(topic):
    """Make a version of the topic that can be used for folder and file naming"""

    # Replaces characters that Windows does not permit in a folder name with an underscore.
    for character in ('\\', '/', ':', '*', '?', '"', '<', '>', '|'):
        topic = topic.replace(character, '_')

    # Removes space or period from the end, as Windows is inconsistent in how it handles folders ending in either.
    topic = topic.rstrip('. ')

    return topic


def topics_sort_save_metadata(df, topic_path, topic_norm):
    """Remove rows with no file found, temporary columns, update temporary column values, and save to a CSV"""

    # Only keeps rows if at least one of the documents was found.
    df = df[(df['in_document_name_present'] == True) | (df['out_document_name_present'] == True)]

    # Removes temporary columns used for identifying the document and topic.
    # The topic split columns are always removed.
    # The document split columns are removed if there is no delimiter (^).
    to_remove = ['in_topic_split', 'out_topic_split']
    if not df['in_document_name'].astype(str).str.contains('\^').any():
        to_remove.append('in_document_name_split')
    if not df['out_document_name'].astype(str).str.contains('\^').any():
        to_remove.append('out_document_name_split')
    df.drop(to_remove, axis=1, inplace=True)

    # Updates any remaining "TBD" in the document_present columns, from rows that have blanks instead of document paths.
    # Makes these columns strings first, or it will break with an AttributeError if the column only has True and False.
    df['in_document_name_present'] = df['in_document_name_present'].astype(str).str.replace('TBD', 'no_path_provided')
    df['out_document_name_present'] = df['out_document_name_present'].astype(str).str.replace('TBD', 'no_path_provided')

    # Removes duplicate rows, from when rows were duplicated to split document name columns or
    # in_topic and out_topic both matched the topic.
    df.drop_duplicates(inplace=True)

    # Saves to the topic folder, unless it has no rows because no files were found.
    # If it already exists from another topic normalized to the same thing, adds to the end of that csv.
    if len(df.index) > 0:
        metadata_path = os.path.join(topic_path, f'{topic_norm}_metadata.csv')
        if os.path.exists(metadata_path):
            df.to_csv(metadata_path, mode='a', header=False, index=False)
        else:
            df.to_csv(metadata_path, index=False)


def update_path(md_path, input_dir):
    """Update a path found in the metadata to match the actual directory structure of the exports"""

    # So far, we have seen three ways that paths are formatted in the metadata:
    # ..\documents\BlobExport\folder\..\file.ext, where the export is \documents\folder\..\file.ext
    #  \\name-office\dos\public\folder\..\file.ext, where the export is \documents\folder\..\file.ext
    # e:\emailobj\folder\file.ext, where export pattern is unknown (none in export)
    if md_path.startswith('..'):
        updated_path = md_path.replace('..', input_dir)
        updated_path = updated_path.replace('\\BlobExport', '')
    elif '\\dos\\public\\' in md_path:
        updated_path = re.sub('\\\\[a-z]+-[a-z]+\\\\dos\\\\public', 'documents', md_path)
        updated_path = input_dir + updated_path
    elif md_path.startswith('e:\\emailobj\\'):
        updated_path = md_path.replace('e:', os.path.join(input_dir, 'documents'))
    else:
        updated_path = 'error_new'

    return updated_path


if __name__ == '__main__':

    # Validates the script argument values and calculates the path to the metadata file.
    # If there are any errors, prints them and exits the script.
    input_directory, csv_path, script_mode, errors_list = check_arguments(sys.argv)
    if len(errors_list) > 0:
        for error in errors_list:
            print(error)
        sys.exit(1)

    # Calculates parent folder of the input_directory, which is where script outputs are saved.
    output_directory = os.path.dirname(input_directory)

    # Reads the metadata file into a pandas dataframe.
    # Reading can be slow, so skips reading if the script mode does not need it.
    if not script_mode in ('appraisal_delete', 'access_restart'):
        md_df = read_metadata(csv_path)

    # For accession, generates reports about the usability of the export.
    # The export is not changed in this mode.
    if script_mode == 'accession':
        print("\nThe script is running in accession mode.")
        print("It will produce usability reports and not change the export.")
        check_metadata_usability(md_df, output_directory)
        check_letter_matching(md_df, output_directory, input_directory)
        topics_report(md_df, output_directory)

    # For appraisal_review, makes reports with metadata for letters that should potentially be deleted or restricted.
    # The metadata is not changed in this mode.
    elif script_mode == 'appraisal_review':
        print("\nThe script is running in appraisal_review mode.")
        print("It will produce report to review for appraisal and restriction decisions and not change the export.")
        find_appraisal_rows(md_df, output_directory)
        restriction_report(md_df, output_directory)

    # For appraisal_delete, deletes letters to implement appraisal decisions.
    # The metadata is not changed in this mode.
    elif script_mode == 'appraisal_delete':
        print("\nThe script is running in appraisal_delete mode.")
        print("It will delete letters due to appraisal but not change the metadata.")
        try:
            appraisal_df = read_csv(os.path.join(output_directory, 'appraisal_delete_log.csv'))
        except FileNotFoundError:
            print("No appraisal_delete_log.csv in the output directory. Cannot do appraisal deletion without it.")
            sys.exit(1)
        delete_appraisal_letters(input_directory, output_directory, appraisal_df)

    # For access, removes rows for appraisal and restriction and columns with PII from the metadata,
    # makes a copy of the data split by calendar year, makes a copy of the letters organized by topic,
    # and makes a CSV with most of the information needed for the finding aid in ArchivesSpace.
    elif script_mode == 'access':
        print("\nThe script is running in access mode.")
        print("It will remove rows for deleted or restricted letters and columns with PII, "
              "make copies of the metadata split by calendar year, "
              "make a copy of the letters to and from constituents organized by topic,"
              "and make the inventory for the finding aid.")
        try:
            appraisal_df = read_csv(os.path.join(output_directory, 'appraisal_delete_log.csv'))
        except FileNotFoundError:
            print("No appraisal_delete_log.csv in the output directory. Cannot do access without it.")
            sys.exit(1)
        try:
            restrict_df = read_csv(os.path.join(output_directory, 'restriction_review.csv'))
        except FileNotFoundError:
            print("No restriction_review.csv in the output directory. Cannot do access without it.")
            sys.exit(1)
        count_initial = len(md_df.index)
        md_df = remove_appraisal_rows(md_df, appraisal_df)
        count_appraisal = len(md_df.index)
        md_df = remove_restricted_rows(md_df, restrict_df)
        count_restricted = len(md_df.index)
        print("\nFor QC")
        print("Rows removed for appraisal:", count_initial - count_appraisal)
        print("Rows removed for restriction:", count_appraisal - count_restricted)
        md_df = remove_pii(md_df)
        save_redacted_metadata(md_df, output_directory)
        topics_sort(md_df, input_directory, output_directory)
        make_finding_aid_inventory(output_directory)

    # For access_restarts, finishes the topics sort and makes the inventory for the finding aid.
    # The rest of access will already be done.
    # Uses topics_sort_metadata.csv and topics_sort_complete.txt (in output_directory from access mode) to restart.
    elif script_mode == 'access_restart':
        print("\nThe script is running in access_restart mode.")
        print("It will continue copying the letters to and from constituents organized by topic, "
              "skipping topics already done prior to the script being stopped,"
              "and make the inventory for the finding aid.")
        md_df = pd.read_csv(os.path.join(output_directory, 'topics_sort_metadata.csv'), dtype=str)
        topics_sort(md_df, input_directory, output_directory, restart=True)
        make_finding_aid_inventory(output_directory)
