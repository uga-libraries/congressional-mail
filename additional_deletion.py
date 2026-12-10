"""
Get file metadata and metadata rows for files that will be deleted after manual appraisal review,
so they can be properly logged and excluded from the access copy redacted metadata.

Prior to running the script, move all files to be deleted into a single directory.
Do not delete any files until after running this script and verifying the log.

Arguments (all required):
    export_type: cms_dif, css_arch, or css_dif
    delete_directory: path to the folder with files to delete (may contain subfolders)
    input_directory: path to the folder with the export
    output_directory: path to the folder where script outputs will be saved

Returns:
    file_deletion_log_addition.csv
    appraisal_delete_log_addition.csv
"""
import csv
from datetime import date, datetime
import hashlib
import os
import pandas as pd
import sys
import time
import cms_data_interchange_format as cms_dif
import css_archiving_format as css_arch
import css_data_interchange_format as css_dif


def check_arguments(arg_list):
    """Verify the required script arguments are present and valid"""

    # Default values for the variables calculated by this function.
    export = None
    delete_dir = None
    input_dir = None
    output_dir = None
    errors = []

    # Tests the values of each argument if the correct number (4) are provided.
    # Otherwise, returns a message about the number of arguments
    if len(arg_list) == 5:
        if arg_list[1] in ('cms_dif', 'css_arch', 'css_dif'):
            export = arg_list[1]
        else:
            errors.append("export_type is not an expected value")
        if os.path.exists(arg_list[2]):
            delete_dir = arg_list[2]
        else:
            errors.append("delete_directory is not a valid directory")
        if os.path.exists(arg_list[3]):
            input_dir = arg_list[3]
        else:
            errors.append("input_directory is not a valid directory")
        if os.path.exists(arg_list[4]):
            output_dir = arg_list[4]
        else:
            errors.append("output_directory is not a valid directory")
    elif len(arg_list) < 5:
        errors.append("At least one of the four required arguments is missing")
    else:
        errors.append("More than the expected four required arguments were provided")

    return export, delete_dir, input_dir, output_dir, errors


def make_df(export, file_path):
    """Make a dataframe with one row, empty except for the file_path, for the appraisal log,
    which is used when the file_path does not match the metadata (likely an error)"""

    if export == 'cms_dif':
        column_names = ['correspondence_type', 'staff', 'date_in', 'date_out', 'tickler_date', 'update_date',
                        'response_type', 'city', 'state', 'zip_code', 'country', 'correspondence_code', 'position',
                        '2C_sequence_number', 'document_type', 'correspondence_document_name', 'file_location',
                        'correspondence_text', 'code_type', 'code', 'code_description', 'inactive_flag']
        df = pd.DataFrame([['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', file_path,
                            'x', 'x', 'x', 'x', 'x', 'x']], columns=column_names)
    elif export == 'css_arch':
        column_names = ['prefix', 'first', 'middle', 'last', 'suffix', 'appellation', 'title', 'org', 'addr1', 'addr2',
                        'addr3', 'addr4', 'city', 'state', 'zip', 'country', 'in_id', 'in_type', 'in_method', 'in_date',
                        'in_topic', 'in_text', 'in_document_name', 'in_fillin', 'out_id', 'out_type', 'out_method',
                        'out_date', 'out_topic', 'out_text', 'out_document_name', 'out_fillin',
                        'in_document_name_split', 'out_document_name_split']
        df = pd.DataFrame([['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                            'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x',
                            file_path, file_path]], columns=column_names)
    elif export == 'css_dif':
        column_names = ['communication_type', 'approved_by', 'status', 'date_in', 'date_out', 'reminder_date',
                        'update_date', 'response_type', 'group_name', 'city', 'state_code', 'zip_code', 'country',
                        'document_type', 'communication_document_name', 'communication_document_id', 'file_location',
                        'file_name', 'text']
        df = pd.DataFrame([['x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', 'x', file_path,
                            'x', 'x', 'x', 'x']], columns=column_names)

    return df


def read_export_metadata(input_dir, export):
    """Read the export metadata file(s) and return it as a single pandas dataframe"""

    # Calculates the path or paths to the metadata in the input_directory
    # and calls the read_metadata() function for this export type.
    if export == 'cms_dif':
        md_path = {'1B':os.path.join(input_dir,'1B.out'),
                   '2A':os.path.join(input_dir,'2A.out'),
                   '2B':os.path.join(input_dir,'2B.out'),
                   '2C':os.path.join(input_dir,'2C.out'),
                   '2D':os.path.join(input_dir,'2D.out'),
                   '8A':os.path.join(input_dir,'8A.out')}
        df = cms_dif.read_metadata(md_path)
    elif export == 'css_arch':
        md_path = os.path.join(input_dir, 'archiving_correspondence.dat')
        df = css_arch.read_metadata(md_path)
    elif export == 'css_dif':
        md_path = {'1B':os.path.join(input_dir,'out_1B.dat'),
                   '2A':os.path.join(input_dir,'out_2A.dat'),
                   '2C':os.path.join(input_dir,'out_2C.dat'),
                   '2D':os.path.join(input_dir,'out_2D.dat')}
        df = css_dif.read_metadata(md_path)

    return df


def update_appraisal_log(output_dir, export, df, file_path):
    """Find rows in the metadata df related to this file and add it to the appraisal log"""

    # Gets all rows where the file path matches the document column.
    # Which column(s) are searched depends on the export.
    # DIF has one document column with a single document path.
    # Archiving has two document columns (in and out) and they can contain multiple paths (delimited by ^)
    if export == 'cms_dif':
        df_match = df[df['correspondence_document_name'] == file_path]
    elif export == 'css_arch':
        # regex=False is to prevent an error for searching for a path, which contains backslashes.
        docs = ['in_document_name', 'out_document_name']
        df_match = df[df[docs].astype(str).agg('|'.join, axis=1).str.contains(file_path, na=False, regex=False)]
    elif export == 'css_dif':
        df_match = df[df['communication_document_name'] == file_path]

    # If there were no matches, makes a df with one row that just contains the file path in the document column,
    # as a record of matching problems.
    if len(df_match) == 0:
        df_match = make_df(export, file_path)

    # Adds to the log if it already exists, or starts the log with a header if it doesn't.
    log_path = os.path.join(output_dir, 'appraisal_delete_log_addition.csv')
    if os.path.exists(log_path):
        df_match.to_csv(log_path, header=False, index=False, mode='a')
    else:
        df_match.to_csv(log_path, header=True, index=False)


def update_delete_log(log_path, file_path):
    """Get information about the specified file and add it to the deletion log"""

    # Get the metadata values required for the log.
    # FileNotFoundError can happen due to path lengths or special characters.
    try:
        size_kb = round(int(os.path.getsize(file_path)) / 1000, 1)
        date_c = datetime.strptime(time.ctime(os.path.getctime(file_path)), '%a %b %d %H:%M:%S %Y').strftime('%Y-%m-%d')
        with open(file_path, 'rb') as f:
            file_data = f.read()
        md5 = hashlib.md5(file_data).hexdigest().upper()
        date_d = date.today().strftime('%Y-%m-%d')
        row = [file_path, size_kb, date_c, date_d, md5, 'ADD REASON FOR DELETION']
    except FileNotFoundError:
        row = [file_path, None, None, None, None, 'Additional deletion: FileNotFoundError']

    # Save the metadata as a row in the log.
    with open(log_path, 'a', newline='') as log:
        log_writer = csv.writer(log)
        log_writer.writerow(row)

if __name__ == '__main__':

    # Validates the script argument values.
    # If there are any errors, prints them and exits the script.
    export_type, delete_directory, input_directory, output_directory, errors_list = check_arguments(sys.argv)
    if len(errors_list) > 0:
        for error in errors_list:
            print(error)
        sys.exit(1)

    # Reads the export metadata,
    # which is needed for later removing these files from the redacted access version of the metadata.
    md_df = read_export_metadata(input_directory, export_type)

    # Starts the deletion log, with a header.
    deletion_log_path = os.path.join(output_directory, 'file_deletion_log_addition.csv')
    with open(deletion_log_path, 'w', newline='') as deletion_log:
        deletion_log_writer = csv.writer(deletion_log)
        deletion_log_writer.writerow(['File', 'SizeKB', 'DateCreated', 'DateDeleted', 'MD5', 'Notes'])

    # Gets the path to every file in the delete_directory and adds it to both logs.
    for root, dirs, files in os.walk(delete_directory):
        for file in files:
            delete_file_path = os.path.join(root, file)
            appraise_file_path = delete_file_path.replace(delete_directory, '..\documents')
            update_appraisal_log(output_directory, export_type, md_df, appraise_file_path)
            update_delete_log(deletion_log_path, delete_file_path)

    # Removes duplicate rows in the appraisal log for css archiving,
    # which happens if both in and out documents match, or if multiple delimited documents match.
    if export_type == 'css_arch':
        appraisal_log_path = os.path.join(output_directory, 'appraisal_delete_log_addition.csv')
        log_df = pd.read_csv(appraisal_log_path, dtype=str)
        log_df.drop_duplicates(inplace=True)
        log_df.to_csv(appraisal_log_path, index=False)