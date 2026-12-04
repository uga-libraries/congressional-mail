"""
Script to automate workflows for an export in the CMS Data Interchange Format.
Required arguments: input_directory (path to the folder with the export) and script_mode.

Script modes
accession: produce usability reports; export not changed
appraisal: produce appraisal and restriction reports; export not changed
appraisal: delete letters due to appraisal; metadata not changed
access: remove metadata rows for appraisal and restrictions and columns for PII,
        make copy of metadata split by calendar year,
        make a copy of incoming and outgoing correspondence in folders by topic
        make the inventory for the finding aid
access_restart: start topics sorting where the script left off,
                make the inventory for the finding aid

For appraisal_delete and access, appraisal_delete_log.csv (made by appraisal_review mode) must be in the output directory.
For access mode, review_restrictions.csv (made by appraisal_review mode) must also be in the output directory.
This allows the archivist to review and edit these documents without needing to update the script.

For access_restart mode, the access mode must have created topics_sort_metadata.csv and topics_sort_complete.txt.
If it didn't get that far, delete the outputs and run the access mode again.
Access mode needs to be restarted periodically because topic sorting takes multiple days
and is prone to the script breaking due to special characters and network restarts.

The finding aid inventory is not made until after topic sorting finishes,
so it will be made either the first time access runs or the last time access_restart runs.
"""
import csv
from datetime import date
import os
from pathlib import Path
import pandas as pd
import shutil
import sys
import css_archiving_format as css_arch
import css_data_interchange_format as css_dif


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
            expected_files = ['1B.out', '2A.out', '2B.out', '2C.out', '2D.out', '8A.out']
            for file in expected_files:
                if os.path.exists(os.path.join(input_dir, file)):
                    # Key is extracted from the filename, for example 2A.out has a key of 2A.
                    md_paths[file[:2]] = os.path.join(input_dir, file)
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
        if arg_list[2] in ('accession', 'appraisal_review', 'appraisal_delete', 'access', 'access_restart'):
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
    doc_df = df.dropna(subset=['correspondence_document_name']).copy()
    doc_df['correspondence_document_name'] = doc_df['correspondence_document_name'].apply(update_path, input_dir=input_dir)
    doc_df['correspondence_document_name'] = doc_df['correspondence_document_name'].str.lower()
    metadata_paths = doc_df['correspondence_document_name'].tolist()

    # Number of metadata rows without a file path.
    blank_total = df['correspondence_document_name'].isna().sum()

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
    """Return the number of rows that don't meet the expected formatting and save the rows to a csv"""

    # Dictionary of expected formatting patterns for each column.
    patterns = {'correspondence_document_name': r'^attachments|^case-custom|^case-files|^documents|^enewsletters|'
                                                r'^form-attachments|^forms|^in-email|^out-custom',
                'date_in': r'^\d{8}$',
                'date_out': r'^\d{8}$',
                'state': r'^[A-Z][A-Z]$',
                'tickler_date': r'^\d{8}$',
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
    expected = ['city', 'state', 'zip_code', 'country', 'correspondence_type', 'staff', 'date_in', 'date_out',
                'tickler_date', 'update_date', 'response_type', 'correspondence_code', 'position',
                '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag']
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
    cdn_mismatch = check_metadata_formatting('correspondence_document_name', df, output_dir)
    date_in_mismatch = check_metadata_formatting('date_in', df, output_dir)
    date_out_mismatch = check_metadata_formatting('date_out', df, output_dir)
    state_mismatch = check_metadata_formatting('state', df, output_dir)
    tickler_mismatch = check_metadata_formatting('tickler_date', df, output_dir)
    update_mismatch = check_metadata_formatting('update_date', df, output_dir)
    zip_mismatch = check_metadata_formatting('zip_code', df, output_dir)

    # Combines the number of formatting errors for the checked columns into a series, for adding to the report.
    # Other columns have "uncheckable", even if the column is missing from the export.
    formatting = pd.Series(data=['uncheckable', state_mismatch, zip_mismatch, 'uncheckable', 'uncheckable',
                                 'uncheckable', date_in_mismatch, date_out_mismatch, tickler_mismatch,
                                 update_mismatch, 'uncheckable', 'uncheckable', 'uncheckable', 'uncheckable',
                                 'uncheckable', cdn_mismatch, 'uncheckable', 'uncheckable', 'uncheckable',
                                 'uncheckable', 'uncheckable', 'uncheckable'], index=expected)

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

    # For every row in df_appraisal, deletes any letter in the correspondence_document_name column except form letters.
    # The letter path has to be reformatted to match the actual export, and an error is logged if it is a new pattern.
    # Form letters are retained.
    df_appraisal = df_appraisal.astype(str)
    for row in df_appraisal.itertuples():
        name = row.correspondence_document_name
        if name != '' and name != 'nan' and not name.startswith('form'):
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
    columns_list = ['correspondence_document_name', 'correspondence_text', 'code_description']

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
    columns_list = ['correspondence_document_name', 'correspondence_text', 'code_description']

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

    # Calls the functions for each appraisal category.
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

    # Makes a log with likely appraisal rows for review for any that are not correct identifications.
    # Rows that fit more than one appraisal category are combined.
    df_appraisal = pd.concat([df_academy, df_casework, df_job, df_recommendation, df_routine], axis=0, ignore_index=True)
    df_appraisal = df_appraisal.astype(str)
    df_appraisal = df_appraisal.groupby([col for col in df_appraisal.columns if col != 'Appraisal_Category'])[
        'Appraisal_Category'].apply(lambda x: '|'.join(map(str, x))).reset_index()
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
    and return as two dfs, one with more certainty (df_rec) and one with less (df_rec_check)"""

    # Makes df with more certainty.
    keywords_list = ['intern rec', 'page rec', 'rec for', 'recommendation']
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
    topics_list = ['Flag Request', 'congrats^scouts'] # for unit tests

    # Makes df where the topic exactly matches one of the items in the topics_list.
    match = df['code_description'].isin(topics_list)
    df_routine = df[match].copy()

    # Adds a column with the appraisal category.
    df_routine['Appraisal_Category'] = 'Routine_Office'

    return df_routine


def form_letter_metadata(input_dir, output_dir):
    """Convert the table with metadata related to form letters into a csv"""

    # Reads the metadata file into a dataframe, including supplying column headings.
    # The untitled columns at the end are present in some of our exports but not named in the export description.
    # Since this is about form letters, it is public information and can be included even though we don't know what it is.
    # Prints an error if the file is not in the expected location.
    md_path = os.path.join(input_dir, '8C.out')
    columns = ['record_type', 'letter_code', 'letter_description', 'document_name', 'owner', 'creation_date',
               'revision_date', 'archive_flag', 'untitled_1', 'untitled_2', 'untitled_3', 'untitled_4']
    try:
        df = pd.read_csv(md_path, delimiter='\t', dtype=str, on_bad_lines='warn', names=columns)
    except FileNotFoundError:
        print(f"\n Could not locate form letter file 8C in {input_dir}")
        return
    except UnicodeDecodeError:
        print(f"\nUnicodeDecodeError when trying to read the form letter file 8C.")
        print("The form letter file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df = pd.read_csv(md_path, delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn', names=columns)

    # Removes the record_type column (the name of the table) because we never retain that.
    df.drop(['record_type'], axis=1, inplace=True)

    # Saves to CSV.
    df.to_csv(os.path.join(output_dir, 'form_letter_metadata.csv'), index=False)


def qc_redacted_metadata(output_dir, year_dict):
    """Make a report checking the contents of the full and by_year redacted metadata
    for when the files are too big to easily open and review"""

    # Paths to the redacted metadata to be checked within the output directory.
    redacted_full = os.path.join(output_dir, 'archiving_correspondence_redacted.csv')
    redacted_by_year = os.path.join(output_dir, 'correspondence_metadata_by_year')

    # Expected columns for this export type.
    expected_columns = ['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                        'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                        '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                        'code_type', 'code', 'code_description', 'inactive_flag']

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

    # Reads each metadata file into a separate dataframe.
    df_1b = read_metadata_file('1B', paths['1B'])
    df_2a = read_metadata_file('2A', paths['2A'])
    df_2b = read_metadata_file('2B', paths['2B'])
    df_2c = read_metadata_file('2C', paths['2C'])
    df_2d = read_metadata_file('2D', paths['2D'])
    df_8a = read_metadata_file('8A', paths['8A'])

    # Removes columns that might identify individual constituents, except columns needed for merging or appraisal.
    # If these were not removed, it would be too much data to merge.
    df_1b = remove_pii(df_1b)
    df_2a = remove_pii(df_2a)
    df_2b = remove_pii(df_2b)
    df_2c = remove_pii(df_2c)
    df_2d = remove_pii(df_2d)
    df_8a = remove_pii(df_8a)

    # Combine the dataframes using ID columns. If the ID is not in 2A (which describes each letter)
    # it is not included in the merged dataframe, to reduce the number of very incomplete rows.
    # Must drop constituent_id_x to continue merging to avoid a pandas MergeError from duplicate column names.
    df = df_2a.merge(df_1b, on='constituent_id', how='left')
    df = df.merge(df_2b, on='correspondence_id', how='left')
    df = df.merge(df_2c, on='correspondence_id', how='left')
    df.drop(['constituent_id_x'], axis=1, inplace=True)
    df = df.merge(df_2d, on='correspondence_id', how='left')
    df = df.merge(df_8a, left_on='correspondence_code', right_on='code', how='left')

    # Remove ID columns only used for merging.
    # Columns needed for appraisal are retained until after metadata rows for appraisal are identified.
    df.drop(['constituent_id_x', 'constituent_id_y', 'constituent_id', 'correspondence_id'],
            axis=1, errors='ignore', inplace=True)

    # Removes blank rows, which are present in some of the data exports.
    # Blank rows have an empty string in every column.
    df.dropna(how='all', inplace=True)

    return df


def read_metadata_file(file_id, file_path):
    """Read a single metadata file into a dataframe, adding column names"""

    # Dictionary of column names for each file.
    columns_dict = {'1B': ['record_type', 'constituent_id', 'address_id', 'address_type', 'primary_flag',
                           'default_address_flag', 'title', 'organization_name', 'address_line_1', 'address_line_2',
                           'address_line_3', 'address_line_4', 'city', 'state', 'zip_code', 'carrier_route',
                           'county', 'country', 'district', 'precinct', 'no_mail_flag', 'agency_code'],
                    '2A': ['record_type', 'constituent_id', 'correspondence_id', 'correspondence_type', 'staff',
                           'date_in', 'date_out', 'tickler_date', 'update_date', 'response_type', 'address_id',
                           'household_flag', 'household_id', 'extra1', 'extra2'],
                    '2B': ['record_type', 'constituent_id', 'correspondence_id', 'correspondence_code', 'position'],
                    '2C': ['record_type', 'constituent_id', 'correspondence_id', '2C_sequence_number',
                           'document_type', 'correspondence_document_name', 'file_location'],
                    '2D': ['record_type', 'constituent_id', 'correspondence_id', '2D_sequence_number', 'text_type',
                           'correspondence_text'],
                    '8A': ['record_type', 'code_type', 'code', 'code_description', 'inactive_flag']}

    # Read into dataframe, with a warning if characters have to be skipped.
    try:
        df = pd.read_csv(file_path, delimiter='\t', dtype=str, on_bad_lines='warn', names=columns_dict[file_id])
    except UnicodeDecodeError:
        print(f"\nUnicodeDecodeError when trying to read the metadata file {file_id}.")
        print("The file will be read by ignoring encoding errors, skipping characters that cause an error.\n")
        df = pd.read_csv(file_path, delimiter='\t', dtype=str, encoding_errors='ignore', on_bad_lines='warn',
                         names=columns_dict[file_id])

    return df


def remove_pii(df):
    """Remove columns with personally identifiable information (name and address) if they are present"""

    # List of column names that should be removed. Includes names and address information
    # and "extra" columns due to extra blank columns at the end of each row in the export.
    # TODO: confirm this list (extra can have hint at subject but is an unexpected column)
    remove = ['record_type', 'address_id', 'address_type', 'primary_flag', 'default_address_flag', 'title',
              'organization_name', 'address_line_1', 'address_line_2', 'address_line_3', 'address_line_4',
              'carrier_route', 'county', 'district', 'precinct', 'no_mail_flag', 'agency_code', 'household_flag',
              'household_id', 'extra1', 'extra2', '2D_sequence_number', 'text_type']

    # Removes every column on the remove list from the dataframe, if they are present.
    # Nothing happens, due to errors="ignore", if any are not present.
    df = df.drop(remove, axis=1, errors='ignore')

    return df


def restriction_report(df, output_dir):
    """Make report of any row with a topic that require restriction if they are about individuals' situations"""

    # List of topics (adjust based on topics_report.csv from accession mode of this script)
    # TODO: update restrict_list for each export
    restrict_list = ['children\'s issues (social issues)', 'civil rights', 'citizen', 'citizenship', 'court',
                     'crime', 'criminal justice', 'health', 'immigrant', 'immigration', 'judicial issues',
                     'migrant', 'refugee', 'social security', 'taxes', 'veterans']

    # Save the subset of the df where the topic matches any term in the restrict list to the output directory.
    # The match is case-insensitive.
    # No report is made if no topics are present.
    report_df = df[df['code_description'].str.lower().isin(restrict_list)]
    if len(report_df.index) > 0:
        report_df.to_csv(os.path.join(output_dir, 'restriction_review.csv'), index=False)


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
                          (pd.to_numeric(df['tickler_date'], errors='coerce').notna()))
    df['year'] = 'undated'
    df.loc[df['use_in'] == True, 'year'] = df['date_in'].astype(str).str[:4]
    df.loc[df['use_out'] == True, 'year'] = df['date_out'].astype(str).str[:4]
    df.loc[df['use_update'] == True, 'year'] = df['update_date'].astype(str).str[:4]
    df.loc[df['use_reminder'] == True, 'year'] = df['tickler_date'].astype(str).str[:4]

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
    """Makes a report with the frequency of each code description, the topic column for this export"""

    # Replace blanks with BLANK so that it is counted as a topic.
    df['code_description'] = df['code_description'].fillna('BLANK')

    # Gets a count for each topic.
    topic_counts = df['code_description'].value_counts().reset_index()
    topic_counts.columns = ['Topic', 'Topic_Count']

    # Saves to a CSV.
    topic_counts.to_csv(os.path.join(output_dir, 'topics_report.csv'), index=False)


def topics_sort(df, input_dir, output_dir, restart=False):
    """Sort copy of all correspondence into folders by topic,
    with the option to restart from where a previous sort left off."""

    # Set up for topic sort varies depending on if this is the first time or a restart.
    # The first time, it updates md_df to df_topics and makes a folder for the sorted files.
    # During restarts, the parameter df is ready to be df_topics and an additional file of topics to skip is read.
    if not restart:
        df_topics = topics_sort_df(df, output_dir)
        os.mkdir(os.path.join(output_dir, 'correspondence_by_topic'))
        skip_list = []
    else:
        df_topics = df.copy()
        skip_df = pd.read_csv(os.path.join(output_dir, 'topics_sort_complete.txt'), header=None)
        skip_list = skip_df[0].tolist()

    # Sorts a copy of all correspondence by topic.
    topic_list = df_topics['code_description'].unique().tolist()
    for topic in topic_list:

        # Skips any topics already done if this is a restart.
        # The topic folder will not be in correspondence_by_topic if all files were missing.
        if topic in skip_list:
            continue

        # Makes folder and metadata df for this topic.
        # The metadata is updated with if the documents are found and eventually saved to the topic folder.
        # The topic has to be normalized to be used for a folder and file name.
        # Check if the topic path exists because there may be multiple variations that normalize to the same thing.
        topic_norm = css_arch.topics_sort_normalize(topic)
        topic_path = os.path.join(output_dir, 'correspondence_by_topic', topic_norm)
        if not os.path.exists(topic_path):
            os.mkdir(topic_path)
        df_topic = df_topics[df_topics['code_description'] == topic].copy()

        # Saves the topic and number of unique files to a log for QC of the number moved.
        # Also prints the information to track progress and if the script appears to be stuck.
        file_count = df_topic['correspondence_document_name'].nunique()
        with open(os.path.join(output_dir, 'topics_sort_expected_file_count.csv'), 'a', newline='') as count_log:
            log_writer = csv.writer(count_log)
            log_writer.writerow([topic_norm, file_count])
        print(f"Starting topic {topic}, which has {file_count} unique document paths in the df")

        # Copies all letters to this topic folder, maintaining all subfolders.
        # Updates df_topic with if the letter was in the export and makes a log of missing letters.
        df_topic = topics_sort_files(df_topic, input_dir, output_dir, topic_path)

        # Cleans up and saves the metadata for this topic.
        topics_sort_save_metadata(df_topic, topic_path, topic_norm)

        # Saves the original (not normalized) version of the topic to a log for if topic sorting needs to be restarted.
        with open(os.path.join(output_dir, 'topics_sort_complete.txt'), 'a') as file:
            file.write(topic + '\n')

    # Deletes empty folders at any level, including folders that only contain empty folders.
    css_arch.topics_sort_delete_empty(os.path.join(output_dir, 'correspondence_by_topic'))


def topics_sort_df(df, output_dir):
    """Update dataframe to remove rows missing topic or document name and add column for missing docs
    and save to a CSV in case topic sorting needs to be restarted to save time"""

    # Removes rows with blank in code_description or correspondence_document_name columns.
    df = df.dropna(subset=['code_description', 'correspondence_document_name'])

    # Adds column for when the files are sorted to indicate if the file was present in the export or not.
    # Assigning a default value of TBD, which will be replaced with a Boolean after sorting.
    df.insert(16, 'correspondence_document_name_present', 'TBD', True)

    # Save the df to the output_directory to use if topic sorting needs to be restarted.
    df.to_csv(os.path.join(output_dir, 'topics_sort_metadata.csv'), index=False)

    return df


def topics_sort_files(df, input_dir, output_dir, folder_path):
    """Copy all documents to a topic folder, update df for if each document was found and log if missing"""

    # Gets a list of unique documents to copy.
    doc_list = df['correspondence_document_name'].unique().tolist()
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

        # Copies the doc to the subfolder matching its original subfolder and updates the df with if it was found.
        # If the doc is not in the expected location, logs it instead.
        # It is common to have docs in the metadata but not in the input directory.
        doc_name = doc.split('\\')[-1]
        doc_new_path = os.path.join(subfolder_path, doc_name)
        try:
            shutil.copy2(doc_current_path, doc_new_path)
            df.loc[df['correspondence_document_name'] == doc, 'correspondence_document_name_present'] = True
        except (FileNotFoundError, PermissionError):
            df.loc[df['correspondence_document_name'] == doc, 'correspondence_document_name_present'] = False
            with open(os.path.join(output_dir, 'topics_sort_file_not_found.csv'), 'a', newline='') as log:
                log_writer = csv.writer(log)
                topic = folder_path.split('\\')[-1]
                log_writer.writerow([topic, doc])

    return df


def topics_sort_save_metadata(df, topic_path, topic_norm):
    """Remove rows with no document and temporary column and save to a CSV"""

    # Only include rows where the document is in the export.
    df = df[df['correspondence_document_name_present'] == True]

    # Remove the "present" column, now that it only has True.
    df = df.drop(['correspondence_document_name_present'], axis=1)

    # Removes duplicate rows. Not sure if this would happen, but have seen in other export type.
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

    # So far, we have seen one way that paths are formatted in the metadata:
    # folder\..\file.ext, where the export is \documents\folder\..\file.ext and folder is one of nine possibilities
    folders = ('attachments', 'case-custom', 'case-files', 'documents', 'enewsletters', 'form-attachments', 'forms',
               'in-email', 'out-custom')
    if md_path.lower().startswith(folders):
        updated_path = os.path.join(input_dir, 'documents', md_path)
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
    if not script_mode in ('appraisal_delete', 'access_restart'):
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
              "make a copy of the letters to and from constituents organized by topic,"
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
        md_df = css_dif.remove_restricted_rows(md_df, restrict_df)
        count_restricted = len(md_df.index)
        print("\nFor QC")
        print("Rows removed for appraisal:", count_initial - count_appraisal)
        print("Rows removed for restriction:", count_appraisal - count_restricted)
        md_df.drop(['correspondence_text'], axis=1, inplace=True)
        md_df.to_csv(os.path.join(output_directory, 'archiving_correspondence_redacted.csv'), index=False)
        split_year(md_df, output_directory)
        form_letter_metadata(input_directory, output_directory)
        topics_sort(md_df, input_directory, output_directory)
        css_dif.make_finding_aid_inventory(output_directory)

    # For access_restarts, finishes the topics sort and makes the inventory for the finding aid.
    # The rest of access will already be done.
    # Uses topics_sort_metadata.csv and topics_sort_complete.txt (in output_directory from access mode) to restart.
    elif script_mode == 'access_restart':
        print("\nThe script is running in access_restart mode.")
        print("It will continue copying the letters to and from constituents organized by topic, "
              "skipping topics already done prior to the script being stopped, "
              "and make the inventory for the finding aid.")
        md_df = pd.read_csv(os.path.join(output_directory, 'topics_sort_metadata.csv'), dtype=str)
        topics_sort(md_df, input_directory, output_directory, restart=True)
        css_dif.make_finding_aid_inventory(output_directory)