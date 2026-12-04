"""
Script to automate workflows for an export in the CSS Data Interchange Format.
Required arguments: input_directory (path to the folder with the export) and script_mode.

Script modes
accession: produce usability reports; export not changed
appraisal: produce appraisal and restriction reports; export not changed
appraisal: delete letters due to appraisal; metadata not changed
access: remove metadata rows for appraisal and restrictions and columns for PII,
        make copy of metadata split by calendar year,
        make a copy of incoming and outgoing correspondence in folders by topic
        make the inventory for the finding aid

For appraisal_delete and access, appraisal_delete_log.csv (made by appraisal_review mode) must be in the output directory.
For access mode, review_restrictions.csv (made by appraisal_review mode) must also be in the output directory.
This allows the archivist to review and edit these documents without needing to update the script.
"""
import csv
from datetime import date
from functools import reduce
import os
from pathlib import Path
import pandas as pd
import shutil
import sys
import css_archiving_format as css_arch


def check_arguments(arg_list):
    """Verify the required script arguments are present and valid and get the paths to the metadata files"""

    # Default values for the variables calculated by this function.
    input_dir = None
    md_paths = {}
    mode = None
    errors = []

    # Both arguments are missing (only the script path is present).
    if len(arg_list) == 1:
        errors.append("Missing required arguments, input_directory and script_mode")

    # At least the first argument is present.
    # Verifies it is a valid path, and if so that it contains the expected metadata files.
    if len(arg_list) > 1:
        if os.path.exists(arg_list[1]):
            input_dir = arg_list[1]
            expected_files = ['out_1B.dat', 'out_2A.dat', 'out_2C.dat', 'out_2D.dat']
            for file in expected_files:
                if os.path.exists(os.path.join(input_dir, file)):
                    # Key is extracted from the filename, for example out_2A.dat has a key of 2A.
                    md_paths[file[4:6]] = os.path.join(input_dir, file)
                else:
                    errors.append(f'No {file} file in the input_directory')
        else:
            errors.append(f"Provided input_directory '{arg_list[1]}' does not exist")

    # Only one required argument is present.
    if len(arg_list) == 2:
        errors.append("Missing one of the required arguments, input_directory or script_mode")

    # Both required arguments are present.
    # Verifies the second is one of the expected modes.
    if len(arg_list) > 2:
        if arg_list[2] in ('accession', 'appraisal_review', 'appraisal_delete', 'access'):
            mode = arg_list[2]
        else:
            errors.append(f"Provided mode '{arg_list[2]}' is not one of the expected modes")

    # More than the expected two required arguments are present.
    if len(arg_list) > 3:
        errors.append("Provided more than the required arguments, input_directory and script_mode")

    return input_dir, md_paths, mode, errors


def check_letter_matching(df, output_dir, input_dir):
    """Compare the files in the metadata to the files in the export,
    reformatting the metadata paths and making all characters lowercase, so they can match"""

    # Makes a list of paths for the letters in the documents folder within the input directory.
    # This way, the metadata files are not counted as missing.
    input_dir_paths = []
    for root, dirs, files in os.walk(os.path.join(input_dir, 'documents')):
        for file in files:
            file_path = os.path.join(root, file)
            file_path = file_path.lower()
            input_dir_paths.append(file_path)

    # Makes a list of paths in the metadata, updating the path to match how the directory is structured in the export.
    doc_df = df.dropna(subset=['communication_document_name']).copy()
    doc_df['communication_document_name'] = doc_df['communication_document_name'].apply(update_path, input_dir=input_dir)
    doc_df['communication_document_name'] = doc_df['communication_document_name'].str.lower()
    metadata_paths = doc_df['communication_document_name'].tolist()

    # Number of metadata rows without a file path.
    blank_total = df['communication_document_name'].isna().sum()

    # Compares the list of file paths in the metadata to the export directory.
    metadata_only = list(set(metadata_paths) - set(input_dir_paths))
    directory_only = list(set(input_dir_paths) - set(metadata_paths))
    match = list(set(metadata_paths) & set(input_dir_paths))

    # Saves a summary of the results.
    metadata_total = len(metadata_only) + len(match) + blank_total
    with open(os.path.join(output_dir, 'usability_report_matching.csv'), 'w', newline='') as report:
        report_writer = csv.writer(report)
        report_writer.writerow(['Category', 'Row/File_Count', 'Row_Percent'])
        report_writer.writerow(['Match', len(match), f'{int(round(len(match) / metadata_total * 100, 0))}%'])
        report_writer.writerow(['Metadata_Only', len(metadata_only), f'{int(round(len(metadata_only) / metadata_total * 100, 0))}%'])
        report_writer.writerow(['Metadata_Blank', blank_total, f'{int(round(blank_total / metadata_total * 100, 0))}%']),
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
    patterns = {'communication_document_name': r'^..\\documents\\',
                'date_in': r'^\d{8}$',
                'date_out': r'^\d{8}$',
                'reminder_date': r'^\d{8}$',
                'state_code': r'^[A-Z][A-Z]$',
                'update_date': r'^\d{8}$',
                'zip_code': r'^\d{5}(-\d{4})?$'}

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


def check_metadata_usability(df, output_dir):
    """Test the usability of the metadata: columns present, number of blanks, and formatting errors"""

    # Tests if all expected columns are present and if there are any unexpected columns.
    column_names = df.columns.tolist()
    expected = ['city', 'state_code', 'zip_code', 'country', 'communication_type', 'approved_by', 'status', 'date_in',
                'date_out', 'reminder_date', 'update_date', 'response_type', 'group_name', 'document_type',
                'communication_document_name', 'communication_document_id', 'file_location', 'file_name', 'text']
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
    cdm_mismatch = check_metadata_formatting('communication_document_name', df, output_dir)
    date_in_mismatch = check_metadata_formatting('date_in', df, output_dir)
    date_out_mismatch = check_metadata_formatting('date_out', df, output_dir)
    reminder_mismatch = check_metadata_formatting('reminder_date', df, output_dir)
    state_mismatch = check_metadata_formatting('state_code', df, output_dir)
    update_mismatch = check_metadata_formatting('update_date', df, output_dir)
    zip_mismatch = check_metadata_formatting('zip_code', df, output_dir)

    # Combines the number of formatting errors for the checked columns into a series, for adding to the report.
    # Other columns have "uncheckable", even if the column is missing from the export.
    formatting = pd.Series(data=['uncheckable', state_mismatch, zip_mismatch, 'uncheckable', 'uncheckable',
                                 'uncheckable', 'uncheckable', date_in_mismatch, date_out_mismatch, reminder_mismatch,
                                 update_mismatch, 'uncheckable', 'uncheckable', 'uncheckable', cdm_mismatch,
                                 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable'], index=expected)

    # Combines the data about each column into a dataframe and saves as a CSV.
    columns_df = pd.concat([columns_present, blank_count, blank_percent, formatting], axis=1)
    columns_df.columns = ['Present', 'Blank_Count', 'Blank_Percent', 'Formatting_Errors']
    columns_df.to_csv(os.path.join(output_dir, 'usability_report_metadata.csv'), index=True, index_label='Column_Name')


def delete_appraisal_letters(input_dir, output_dir, df_appraisal):
    """Deletes letters received from constituents and individual letters sent back by the office
    because they are one of the types of letters not retained for appraisal reasons"""

    # Creates a file deletion log, with a header row.
    log_path = os.path.join(output_dir, f"file_deletion_log_{date.today().strftime('%Y-%m-%d')}.csv")
    css_arch.file_deletion_log(log_path, None, 'header')

    # For every row in df_appraisal, deletes any letter in the communication_document_name column except form letters.
    # The letter path has to be reformatted to match the actual export, and an error is logged if it is a new pattern.
    # Form letters are retained.
    df_appraisal = df_appraisal.astype(str)
    for row in df_appraisal.itertuples():
        name = row.communication_document_name
        if name != '' and name != 'nan' and 'formletters' not in name:
            file_path = update_path(name, input_dir)
            if file_path == 'error_new':
                css_arch.file_deletion_log(log_path, name, 'Cannot determine file path: new path pattern in metadata')
            else:
                try:
                    css_arch.file_deletion_log(log_path, file_path, row.Appraisal_Category)
                    os.remove(file_path)
                except FileNotFoundError:
                    css_arch.file_deletion_log(log_path, file_path, 'Cannot delete: FileNotFoundError')


def df_search(df, keywords_list, category):
    """Returns a df with all rows that contain any of the keywords indicating this category of appraisal"""

    # Columns to search, which are the ones that reasonably might indicate appraisal.
    columns_list = ['communication_document_name', 'file_name', 'group_name', 'text']

    # Makes a dataframe with any row containing one of the keywords in at lease one of the columns searched.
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
    columns_list = ['communication_document_name', 'file_name', 'group_name', 'text']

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


def find_academy_rows(df):
    """Find metadata rows with keywords that indicate they might be academy applications
    and return as two dfs, one with more certainty (df_academy) and one with less (df_academy_check)"""

    # Makes df with more certainty.
    keywords_list = ['academy']
    df_academy, df_unmatched = df_search(df, keywords_list, 'Academy_Application')

    # Makes df with less certainty, only searching rows that are not in df_academy, to find for new patterns.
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

    # Makes df with more certainty, combining group starts with "case", exact column matches and partial matches.
    group = df['group_name'].str.lower().str.startswith('case', na=False)
    df_group_startswith = df[group]
    df_group_startswith['Appraisal_Category'] = 'Casework'
    df_unmatched = df[~group]

    exact_list = ['CASE', 'Case', 'case', 'CASE!', 'Case!', 'case!']
    df_casework_exact, df_unmatched = df_search_exact(df_unmatched, exact_list, 'Casework')

    keywords_list = ['added to case', 'already open', 'case closed', 'case file', 'case for', 'case has', 'case issue',
                    'case open', 'case work', 'casework', 'closed case', 'forwarded to me', 'initialssacase',
                    'open case', 'open sixth district cases', 'prison case', 'started case']
    df_casework_partial, df_unmatched = df_search(df_unmatched, keywords_list, 'Casework')

    df_casework = pd.concat([df_group_startswith, df_casework_exact, df_casework_partial], ignore_index=True)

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
    keywords_list = 'intern rec', 'page rec', 'rec for', 'recommendation'
    df_rec, df_unmatched = df_search(df, keywords_list, 'Recommendation')

    # Makes df with less certainty, only searching rows that are not in df_recommendation, to look for new keywords.
    check_list = ['rec']
    df_rec_check, df_unmatched = df_search(df_unmatched, check_list, 'Recommendation')

    return df_rec, df_rec_check


def find_routine_office_rows(df):
    """Find metadata rows with topics that indicate they are routine office transactions
    and return as a df"""

    # Topics list: updated for every export based on the topics_report.csv
    # Because it is an exact match, include every delimited pairing, if applicable.
    # TODO: update topics list for each export
    # topics_list = []
    topics_list = ['Flag Request', 'congrats^scouts']  # for unit tests

    # Makes df where the topic exactly matches one of the items in the topics_list.
    match = df['group_name'].isin(topics_list)
    df_routine = df[match].copy()

    # Adds a column with the appraisal category.
    df_routine['Appraisal_Category'] = 'Routine_Office'

    return df_routine


def form_letter_metadata(input_dir, output_dir):
    """Combine metadata from the tables related to form letters to a single csv"""

    # Read each metadata file into a separate dataframe, including supplying column headings.
    df_6a = form_letter_metadata_read('6A', input_dir)
    df_6b = form_letter_metadata_read('6B', input_dir)
    df_6c = form_letter_metadata_read('6C', input_dir)
    df_6d = form_letter_metadata_read('6D', input_dir)
    df_6f = form_letter_metadata_read('6F', input_dir)

    # Merge all dataframes into a single dataframe, always using the column 'document_id', and saves to CSV.
    # TODO: error handling if a df returns None
    df = reduce(lambda left, right: pd.merge(left, right, on=['document_id'], how='outer'),
                [df_6a, df_6b, df_6c, df_6d, df_6f])
    df.to_csv(os.path.join(output_dir, 'form_letter_metadata.csv'), index=False)


def form_letter_metadata_read(table_id, input_dir):
    """Read a single form letter metadata table into a dataframe or return an error"""

    columns_dict = {'6A': ['record_type', 'document_id', 'version', 'document_grouping_id', 'document_type',
                           'document_display_name', 'document_description', 'document_name_6A', 'created_by',
                           'revised_by', 'approved_by', 'creation_date', 'revision_date', 'last_used_date',
                           'status', 'inactive_flag', 'virtual_directory'],
                    '6B': ['record_type', 'document_id', 'fill-in_field_name', 'label'],
                    '6C': ['record_type', 'document_id', 'code', 'code_type'],
                    '6D': ['record_type', 'document_id', 'document_name_6D', 'user_id', 'attached_date', 'text',
                           'form_letter_attachment_flag', 'file_name'],
                    '6F': ['record_type', 'document_id', 'owned_by']}

    table_path = os.path.join(input_dir, f'out_{table_id}.dat')
    try:
        df = pd.read_csv(table_path, delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_dict[table_id])
    except FileNotFoundError:
        print(f"\n Could not locate file for table {table_id} in {input_dir}")
        return None
    except UnicodeDecodeError:
        print(f"\nUnicodeDecodeError when trying to read the file for table {table_id}.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df = pd.read_csv(table_path, delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                         names=columns_dict[table_id])

    # Remove the record_type column, which every dataframe has, because it isn't helpful
    # and prevents a more efficient way to merge all 5 at once.
    df.drop(['record_type'], axis=1, inplace=True)

    return df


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

        # Gets the dates from "date_in" column from this topic's metadata.csv (formatted YYYYMMDD)
        # and calculates the earliest and latest year.
        # Years are converted to integers to remove the .0 added when there is a blank in the date column.
        # Assigns a default if the file isn't found, which can happen due to path lengths.
        try:
            topic_csv = os.path.join(topics_dir, topic, f'{topic}_metadata.csv')
            df = pd.read_csv(topic_csv, dtype=str)
            df['year'] = df['date_in'].astype(str).str[:4]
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
                         'TBD', 'Whole', 'TBD', 'gigabyte(s)','electronic_records', 'electronic_records',
                         f'ER collid-access-{id_sequential:06d}', f'collid-access-{id_sequential:06d}'])
        writer.writerow(['Form Letters [electronic files]', '2', 'file', 'True', '', 'TBD', 'TBD', 'TBD', 'TBD',
                         'Whole', 'TBD', 'gigabyte(s)','electronic_records', 'electronic_records',
                         f'ER collid-access-{id_sequential+1:06d}', f'collid-access-{id_sequential+1:06d}'])
        writer.writerow(['Original Export [electronic files]', '2', 'file', 'True', 'True', 'TBD', 'TBD', 'TBD', 'TBD',
                         'Whole', 'TBD', 'gigabyte(s)','electronic_records', 'electronic_records', 'TBD', 'TBD'])


def qc_redacted_metadata(output_dir, year_dict):
    """Make a report checking the contents of the full and by_year redacted metadata
    for when the files are too big to easily open and review"""

    # Paths to the redacted metadata to be checked within the output directory.
    redacted_full = os.path.join(output_dir, 'archiving_correspondence_redacted.csv')
    redacted_by_year = os.path.join(output_dir, 'correspondence_metadata_by_year')

    # Expected columns for this export type.
    expected_columns = ['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                        'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                        'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                        'file_name']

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


def read_metadata(paths):
    """Combine the metadata files into a dataframe"""
    # TODO read 2B if we receive an export that includes that table (better topic information)

    # Read each metadata file in the paths dictionary into a separate dataframe,
    # including supplying the column headings.
    columns_1b = ['record_type', 'person_id', 'address_id', 'address_type', 'primary_flag', 'default_address_flag',
                  'title', 'organization_name', 'address_line_1', 'address_line_2', 'address_line_3', 'address_line_4',
                  'city', 'state_code', 'zip_code', 'carrier_route', 'county', 'country', 'district', 'precinct',
                  'no_mail_flag', 'deliverability', 'extra1', 'extra2', 'extra3', 'extra4']
    columns_2a = ['record_type', 'person_id', 'communication_id', 'workflow_id', 'workflow_person_id',
                  'communication_type', 'user_id', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                  'update_date', 'response_type', 'address_id', 'email_address', 'household_flag', 'household_id',
                  'group_name', 'salutation', 'extra', 'extra5', 'extra6', 'extra7', 'extra8', 'extra9']
    columns_2c = ['record_type', 'person_id', 'communication_id', 'document_type', 'communication_document_name',
                  'communication_document_id', 'file_location', 'file_name']
    columns_2d = ['record_type', 'person_id', 'communication_id', '2d_sequence_number',
                  'text', 'date', 'time', 'user_id']

    try:
        df_1b = pd.read_csv(paths['1B'], delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_1b)
    except UnicodeDecodeError:
        print("\nUnicodeDecodeError when trying to read the metadata file 1B.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df_1b = pd.read_csv(paths['1B'], delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                            names=columns_1b)

    try:
        df_2a = pd.read_csv(paths['2A'], delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_2a)
    except UnicodeDecodeError:
        print("\nUnicodeDecodeError when trying to read the metadata file 2A.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df_2a = pd.read_csv(paths['2A'], delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                            names=columns_2a)

    try:
        df_2c = pd.read_csv(paths['2C'], delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_2c)
    except UnicodeDecodeError:
        print("\nUnicodeDecodeError when trying to read the metadata file 2C.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df_2c = pd.read_csv(paths['2C'], delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                            names=columns_2c)

    try:
        df_2d = pd.read_csv(paths['2D'], delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_2d)
    except UnicodeDecodeError:
        print("\nUnicodeDecodeError when trying to read the metadata file 2D.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df_2d = pd.read_csv(paths['2D'], delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                            names=columns_2d)

    # Removes unneeded columns from each dataframe, except for ID columns needed for merging.
    # Otherwise, it would be too much data to merge.
    df_1b = remove_pii(df_1b)
    df_2a = remove_pii(df_2a)
    df_2c = remove_pii(df_2c)

    # Only using 2d for appraisal because of the free text field.
    # Drop the rest of the columns now and text after appraisal rows are identified.
    # Some columns overlap with columns kept in other tables, so not using remove_pii().
    df_2d = df_2d.drop(['record_type', 'person_id', '2d_sequence_number', 'date', 'time', 'user_id'],
                       axis=1, errors='ignore')

    # Combine the dataframes using ID columns. If the ID is not in 2A (which describes each letter)
    # it is not included in the merged dataframe, to reduce the number of very incomplete rows.
    df = df_2a.merge(df_1b, on='person_id', how='left')
    df = df.merge(df_2c, on='communication_id', how='left')
    df = df.merge(df_2d, on='communication_id', how='left')

    # Remove ID columns only used for merging.
    df = df.drop(['person_id_x', 'person_id_y', 'communication_id'], axis=1, errors='ignore')

    # Removes blank rows, which are present in some of the data exports.
    df.dropna(how='all', inplace=True)

    return df


def remove_pii(df):
    """Remove columns with personally identifiable information (name and address) if they are present"""

    # List of column names to remove because they include constituent names or addresses.
    remove = ['record_type', 'address_id', 'address_type', 'primary_flag', 'default_address_flag',
              'title', 'organization_name', 'address_line_1', 'address_line_2', 'address_line_3', 'address_line_4',
              'carrier_route', 'county', 'district', 'precinct', 'no_mail_flag', 'deliverability', 'workflow_id',
              'workflow_person_id', 'user_id', 'address_id_y', 'email_address', 'household_flag', 'household_id',
              'salutation', 'extra', 'extra1', 'extra2', 'extra3', 'extra4', 'extra5', 'extra6', 'extra7',
              'extra8', 'extra9']

    # Removes every column on the remove list from the dataframe, if they are present.
    # Nothing happens, due to errors="ignore", if any are not present.
    df = df.drop(remove, axis=1, errors='ignore')

    return df


def remove_restricted_rows(df, df_restrict):
    """Remove metadata rows for restricted letters (in preservation but not access copy) and return the updated df"""

    # Makes an updated dataframe with just rows in df that are not in df_restrict.
    df_merge = df.merge(df_restrict, how='left', indicator=True)
    df_update = df_merge[df_merge['_merge'] == 'left_only'].drop(columns=['_merge'])

    return df_update


def restriction_report(df, output_dir):
    """Make report of any row with a topic that require restriction if they are about individuals' situations"""
    # TODO: update lists for each export

    crime_list = ['court', 'crime', 'hate', 'jud batch', 'jud54', 'judicial', 'judiciary', 'lawtrust', 'legal', 'police', 'prison', 'secret', 'selfdef']
    crime_df = df[df['group_name'].str.contains('|'.join(crime_list), case=False, na=False)]
    crime_df.to_csv(os.path.join(output_dir, 'restriction_review_crime.csv'), index=False)

    fin_list = ['assistance', 'bank', 'bkrptcy', 'bnkrpcty', 'mortgage', 'social_security', 'social security', 'tax', 'welfare']
    fin_df = df[df['group_name'].str.contains('|'.join(fin_list), case=False, na=False)]
    fin_df.to_csv(os.path.join(output_dir, 'restriction_review_financial.csv'), index=False)

    health_list = ['drug', 'health', 'hospice', 'med', 'mental', 'tricare', 'vet']
    health_df = df[df['group_name'].str.contains('|'.join(health_list), case=False, na=False)]
    health_df.to_csv(os.path.join(output_dir, 'restriction_review_health.csv'), index=False)

    imm_list = ['alien', 'amnesty', 'children at the border', 'citizen', 'daca', 'detainee', 'dream', 'green card', 'illegal', 'imm', 'refugee', 'visa']
    imm_df = df[df['group_name'].str.contains('|'.join(imm_list), case=False, na=False)]
    imm_df.to_csv(os.path.join(output_dir, 'restriction_review_immigration.csv'), index=False)


def split_year(df, output_dir):
    """Make one metadata CSV per calendar year for smaller amount of data to review"""

    # Makes a folder for all the CSVs.
    year_dir = os.path.join(output_dir, 'correspondence_metadata_by_year')
    os.mkdir(year_dir)

    # Makes a column with the year, which uses each of the four date columns in order of priority and then "undated".
    # If a column has date information, it is formatted YYYYMMDD.
    df['use_in'] = pd.to_numeric(df['date_in'], errors='coerce').notna()
    df['use_out'] = (df['use_in'] == False) & (pd.to_numeric(df['date_out'], errors='coerce').notna())
    df['use_update'] = ((df['use_in'] == False) & (df['use_out'] == False) &
                        (pd.to_numeric(df['update_date'], errors='coerce').notna()))
    df['use_reminder'] = ((df['use_in'] == False) & (df['use_out'] == False) & (df['use_update'] == False) &
                          (pd.to_numeric(df['reminder_date'], errors='coerce').notna()))
    df['year'] = 'undated'
    df.loc[df['use_in'] == True, 'year'] = df['date_in'].astype(str).str[:4]
    df.loc[df['use_out'] == True, 'year'] = df['date_out'].astype(str).str[:4]
    df.loc[df['use_update'] == True, 'year'] = df['update_date'].astype(str).str[:4]
    df.loc[df['use_reminder'] == True, 'year'] = df['reminder_date'].astype(str).str[:4]

    # Saves the rows for each year to a separate CSV.
    # The columns used to calculate year are first removed, so the metadata CSVs only have the original columns.
    for year, year_df in df.groupby('year'):
        year_df = year_df.drop(['use_in', 'use_out', 'use_update', 'use_reminder', 'year'], axis=1)
        year_df.to_csv(os.path.join(year_dir, f'{year}.csv'), index=False)

    # Makes a report checking the redacted metadata while the year information is still in the df.
    year_dict = df['year'].value_counts().to_dict()
    qc_redacted_metadata(output_dir, year_dict)

    # Removes the year rows from the primary df, so it isn't present for the last step (sort by topic).
    df.drop(['use_in', 'use_out', 'use_update', 'use_reminder', 'year'], axis=1, inplace=True)


def topics_report(df, output_dir):
    """Makes a report with the frequency of each group name, the only topic information we've seen in exports so far"""
    # TODO switch to actual topic if we receive that file

    # Replace blanks with BLANK so that it is counted as a topic.
    df['group_name'] = df['group_name'].fillna('BLANK')

    # Gets a count for each topic.
    topic_counts = df['group_name'].value_counts().reset_index()
    topic_counts.columns = ['Topic', 'Topic_Count']

    # Saves to a CSV.
    topic_counts.to_csv(os.path.join(output_dir, 'topics_report.csv'), index=False)


def topics_sort(input_dir, output_dir):
    """Sort copy of all correspondence into folders by topic."""

    # Reads the metadata for documents to try to sort and a list of topics to sort in this iteration of the script.
    # To do part at a time, edit the list of topics to only include a subset.
    # If either are missing, quit the script with a warning.
    try:
        df = pd.read_csv(os.path.join(output_dir, 'topics_sort_metadata.csv'), dtype=str)
        topics_list = pd.read_csv(os.path.join(output_dir, 'topics_unique.csv'))['topic'].values.tolist()
    except FileNotFoundError:
        print("For topic sort, must have topics_sort_metadata.csv and topics_unique.csv in the output directory")
        sys.exit(1)

    # Sorts a copy of all correspondence by topic.
    for topic in topics_list:

        # Makes folder and metadata df for this topic.
        # The metadata is updated with if the documents are found and eventually saved to the topic folder.
        topic_path = os.path.join(output_dir, 'correspondence_by_topic', topic)
        os.mkdir(topic_path)
        df_topic = df[df['topic'] == topic].copy()
        print(f"Starting topic {topic}, which has {df_topic['communication_document_name'].nunique()} "
              f"unique document paths in the df")

        # Sorts each group within a topic. Topics may have one or more groups.
        group_list = df_topic['group_name'].unique().tolist()
        for group in group_list:

            # Makes a folder for each group within this topic.
            # The group must be normalized to replace characters that cannot be in a folder name with an underscore.
            # Checks if the folder exists because there may be multiple variations that normalize to the same thing.
            group_norm = css_arch.topics_sort_normalize(group)
            group_path = os.path.join(topic_path, group_norm)
            if not os.path.exists(group_path):
                os.mkdir(group_path)

            # Sorts correspondence for the group, maintaining all subfolders.
            # Updates df_topic with if the letter was in the export and makes a log of missing letters.
            df_topic = topics_sort_files(df_topic, input_dir, output_dir, group, group_path)

        # Saves the metadata to a csv for the topic once all groups within the topic have been sorted.
        topics_sort_save_metadata(df_topic, topic_path, topic)

    # Deletes empty folders at any level, including folders that only contain empty folders.
    topics_sort_delete_empty(os.path.join(output_dir, 'correspondence_by_topic'))


def topics_sort_delete_empty(topic_dir):
    """Delete empty folders in correspondence_by_topic, including folders that only contain empty folders"""
    print("\nDeleting empty folders at all levels")
    for root, dirs, files in os.walk(topic_dir, topdown=False):
        for dir_name in dirs:
            dir_path = os.path.join(root, dir_name)
            if not os.listdir(dir_path):
                os.rmdir(dir_path)


def topics_sort_files(df, input_dir, output_dir, group_name, group_folder_path):
    """Copy all documents to a group folder, update df for if each document was found and log if missing"""
    # Gets a list of unique documents of the specified group to copy.
    doc_list = df[df['group_name'] == group_name]['communication_document_name'].unique().tolist()
    for doc in doc_list:

        # Gets the path for the current doc location by updating the path from the metadata.
        doc_current_path = update_path(doc, input_dir)

        # If the current path isn't an error (which would break the script trying to calculate the relative path),
        # Gets the path for the subfolder for where the doc will be saved and makes the folder if it doesn't exist.
        # The path replicates all original subfolders within the export.
        # If it is an error, it will be logged in the next step when the path doesn't exist.
        if doc_current_path == 'error_new':
            subfolder_path = 'error'
        else:
            doc_relative_path = Path(doc_current_path).relative_to(os.path.join(input_dir, 'documents'))
            subfolder_path = os.path.join(group_folder_path, os.path.dirname(doc_relative_path))
            if not os.path.exists(subfolder_path):
                os.makedirs(subfolder_path)

        # Copies the doc to the to_constituents or from_constituents folder and updates the df with if it was found.
        # If the doc is not in the expected location, or is a folder (PermissionError), logs it instead.
        # It is common to have docs in the metadata but not in the input directory.
        doc_name = doc.split('\\')[-1]
        doc_new_path = os.path.join(subfolder_path, doc_name)
        try:
            shutil.copy2(doc_current_path, doc_new_path)
            df.loc[df['communication_document_name'] == doc, 'communication_document_name_present'] = True
        except (FileNotFoundError, PermissionError):
            df.loc[df['communication_document_name'] == doc, 'communication_document_name_present'] = False
            with open(os.path.join(output_dir, 'topics_sort_move_errors.csv'), 'a', newline='') as log:
                log_writer = csv.writer(log)
                topic = group_folder_path.split('\\')[-2]
                group = group_folder_path.split('\\')[-1]
                log_writer.writerow([topic, group, doc])

    return df


def topics_sort_prep(output_dir):
    """Make metadata file with rows for files to try to sort topically, using CSVs in the output directory"""

    # Read the two expected CSV files (redacted metadata and topic information) into dataframes.
    # If either are missing, quit the script with a warning.
    try:
        df = pd.read_csv(os.path.join(output_dir, 'archiving_correspondence_redacted.csv'), dtype=str)
        topic_df = pd.read_csv(os.path.join(output_dir, 'topics_group_name.csv'))
    except FileNotFoundError:
        print("For topic sort prep, must have archiving_correspondence_redacted.csv and topics_group_name.csv "
              "in the output directory")
        sys.exit(1)

    # Add topic information to metadata df, but only if the group_name is in the metadata df.
    # It is possible for all rows of a group_name to be removed for appraisal or restriction by this point.
    df = df.merge(topic_df, on='group_name', how='left')

    # Remove rows that do not have enough information to topic sort:
    # no group_name, no document path, and/or topic is EXCLUDE because the group_name has no topical information.
    df = df.dropna(subset=['group_name', 'communication_document_name'])
    df = df[df['topic'] != 'EXCLUDE']

    # Add a column for tracking which files are present in the export during sorting.
    df.insert(15, 'communication_document_name_present', 'TBD', True)

    # Save the metadata to a CSV for easy restarting of the sort process, which is very time-consuming.
    df.to_csv(os.path.join(output_dir, 'topics_sort_metadata.csv'), index=False)

    # Make a folder for the topic sorted version of the export.
    os.mkdir(os.path.join(output_dir, 'correspondence_by_topic'))

def topics_sort_save_metadata(df, topic_path, topic):
    """Remove rows with no document and temporary column and save to a CSV"""

    # Only include rows where the document is in the export.
    df = df[df['communication_document_name_present'] == True]

    # Remove the "present" column, now that it only has True and the topic column
    # as the only other column added by the script to the original metadata. The topic is in the file name.
    df = df.drop(['communication_document_name_present', 'topic'], axis=1)

    # Removes duplicate rows. Not sure if this would happen, but can in other export types.
    df.drop_duplicates(inplace=True)

    # Saves the updated dataframe to the folder for this topic within correspondence_by_topic if any rows remain.
    if len(df.index) > 0:
        metadata_path = os.path.join(topic_path, f'{topic}_metadata.csv')
        df.to_csv(metadata_path, index=False)


def update_path(md_path, input_dir):
    """Update a path found in the metadata to match the actual directory structure of the exports"""

    # So far, we have seen one way that paths are formatted in the metadata:
    # ..\documents\folder\..\file.ext, where the export is \documents\folder\..\file.ext
    # and some files may contain an additional '..', so only the first instance of it is replaced.
    if md_path.startswith('..\\documents'):
        updated_path = md_path.replace('..', input_dir, 1)
    else:
        updated_path = 'error_new'

    return updated_path


if __name__ == '__main__':

    # Validates the script argument values and calculates the paths to the metadata files.
    # If there are any errors, prints them and exits the script.
    input_directory, metadata_paths_dict, script_mode, errors_list = check_arguments(sys.argv)
    if len(errors_list) > 0:
        for error in errors_list:
            print(error)
        sys.exit(1)

    # Calculates parent folder of the input_directory, which is where script outputs are saved.
    output_directory = os.path.dirname(input_directory)

    # Reads the metadata files, removes columns with PII, and combines into a pandas dataframe.
    # Columns with PII must be removed now to save memory, given the size of the data.
    # Reading can be slow, so skips reading if the script mode does not need it.
    if not script_mode == 'appraisal_delete':
        md_df = read_metadata(metadata_paths_dict)

    # For accession, generates reports about the usability of the export.
    # The export is not changed in this mode.
    if script_mode == 'accession':
        print("\nThe script is running in accession mode.")
        print("It will produce usability reports and not change the export.")
        check_metadata_usability(md_df, output_directory)
        check_letter_matching(md_df, output_directory, input_directory)
        topics_report(md_df, output_directory)

    # For appraisal_review, makes reports with metadata for letters that should potentially be deleted or restricted.
    # The export is not changed in this mode.
    elif script_mode == 'appraisal_review':
        print("\nThe script is running in appraisal_review mode.")
        print("It will produce reports to review for appraisal and restriction decisions and not change the export.")
        find_appraisal_rows(md_df, output_directory)
        restriction_report(md_df, output_directory)

    # For appraisal_delete, deletes letters to implement appraisal decisions.
    # The metadata is not changed in this mode.
    elif script_mode == 'appraisal_delete':
        print("\nThe script is running in appraisal_delete mode.")
        print("It will delete letters due to appraisal but not change the metadata.")
        try:
            appraisal_df = css_arch.read_csv(os.path.join(output_directory, 'appraisal_delete_log.csv'))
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
              "make a copy of the letters to and from constituents organized by topic, "
              "and make the inventory for the finding aid.")
        try:
            appraisal_df = css_arch.read_csv(os.path.join(output_directory, 'appraisal_delete_log.csv'))
        except FileNotFoundError:
            print("No appraisal_delete_log.csv in the output directory. Cannot do access without it.")
            sys.exit(1)
        try:
            restrict_df = css_arch.read_csv(os.path.join(output_directory, 'restriction_review.csv'))
        except FileNotFoundError:
            print("No restriction_review.csv in the output directory. Cannot do access without it.")
            sys.exit(1)
        count_initial = len(md_df.index)
        md_df = css_arch.remove_appraisal_rows(md_df, appraisal_df)
        count_appraisal = len(md_df.index)
        md_df = remove_restricted_rows(md_df, restrict_df)
        count_restricted = len(md_df.index)
        print("\nFor QC")
        print("Rows removed for appraisal:", count_initial - count_appraisal)
        print("Rows removed for restriction:", count_appraisal - count_restricted)
        md_df.drop(['text'], axis=1, inplace=True)
        md_df.to_csv(os.path.join(output_directory, 'archiving_correspondence_redacted.csv'), index=False)
        form_letter_metadata(input_directory, output_directory)
        split_year(md_df, output_directory)
        topics_sort_prep(output_directory)
        #topics_sort(input_directory, output_directory)
        make_finding_aid_inventory(output_directory)

