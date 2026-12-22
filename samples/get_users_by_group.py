""" 
This script shows how to obtain the members of a given group of Admin Console

License: MIT License

    Copyright (c) 2027 Adobe Inc.

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

Documentation:
    https://adobe-apiplatform.github.io/umapi-documentation/en/api/getUsersByGroup.html
"""

import csv
import json
import requests

from random import randint
from time import sleep
from urllib.parse import quote
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

# FILL IN THESE DETAILS
#----------------------
ACCESS_TOKEN = ''
CLIENT_ID = ''
ORG_ID = ''
# admin console user group name or product license configuration name
GROUP_NAME = ''
DIRECT_ONLY = False
# False = get the direct and indirect members of the group
# True = get only the direct members of the group
CSV_FILENAME = 'umapi_users.csv'
#----------------------

# base API endpoint
UMAPI_URL = 'https://usermanagement.adobe.io/v2/usermanagement/users/'

# API retry settings
MAX_RETRIES = 4
TIMEOUT = 120.0
RANDOM_MAX = 5
FIRST_DELAY = 3
RETRY_STATUS_CODES = {429, 502, 503, 504}

# THROTTLING WARNING: do not run this script more than once an hour if
# the query is for the same group name

def get_retry_delay(response, attempt):
    """
    Calculate retry delay using exponential backoff with jitter.
    If the API provides a Retry-After header, it uses its value.
    """
    retry_after = response.headers.get('Retry-After')
    if retry_after:
        try:
            return max(0, int(retry_after))
        except ValueError:
            try:
                retry_date = parsedate_to_datetime(retry_after)
                if retry_date.tzinfo is None:
                    retry_date = retry_date.replace(tzinfo=timezone.utc)
                return max(0, (retry_date - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass

    # Exponential backoff with random jitter
    delay = FIRST_DELAY * (2 ** (attempt - 1)) + randint(0, RANDOM_MAX)
    return delay

def make_call(method, url, body=None, session=None):
    """
    Execute an Adobe UMAPI request with retry handling.
    """
    headers = {
        'Accept': 'application/json',
        'x-api-key': CLIENT_ID,
        'Authorization': f'Bearer {ACCESS_TOKEN}'
    }
    requester = session if session is not None else requests

    for num_attempt in range(1, MAX_RETRIES + 1):
        try:
            print(f'Calling {method} {url} (attempt {num_attempt}/{MAX_RETRIES})')
            request_kwargs = {'headers': headers, 'timeout': TIMEOUT}
            if body is not None:
                request_kwargs['json'] = body
            response = requester.request(method, url, **request_kwargs)

            if response.status_code == 200:
                return response.json()

            # Retryable HTTP status codes
            elif response.status_code in RETRY_STATUS_CODES:
                print(f'UMAPI temporary error: HTTP {response.status_code}')
                if num_attempt == MAX_RETRIES:
                    response.raise_for_status()
                retry_wait = get_retry_delay(response, num_attempt)

            # Non-retryable HTTP errors
            else:
                print(
                    f'Unexpected HTTP Status: '
                    f'{response.status_code}: {response.text}'
                )
                response.raise_for_status()
                raise RuntimeError(
                    f'Unexpected HTTP status: {response.status_code}'
                )

        # Retry temporary connection failures
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            print(f'Connection error: {e}')
            if num_attempt == MAX_RETRIES:
                raise RuntimeError(f'UMAPI request failed after {MAX_RETRIES} attempts')
            retry_wait = (FIRST_DELAY * (2 ** (num_attempt - 1)) + randint(0, RANDOM_MAX))

        if num_attempt < MAX_RETRIES:
            print(f'Next retry in {retry_wait:.2f} seconds...')
            sleep(retry_wait)

    raise RuntimeError(f'UMAPI request failed after {MAX_RETRIES} attempts')


def get_users_by_group(group_name):
    """
    Retrieve all members of a given group
    Handles paginated responses using the lastPage statement
    """
    page_index = 0
    users_list = []

    # URL-encode group name
    group_name = quote(group_name, safe='')

    # Direct/indirect membership query management
    direct = f'?directOnly={str(DIRECT_ONLY).lower()}'
    method = 'GET'
    with requests.Session() as session:
        while True:
            url = UMAPI_URL + ORG_ID  + '/' + str(page_index) + '/'+ group_name + direct
            response = make_call(method, url, session=session)

            # Validate API response
            if not isinstance(response, dict):
                raise ValueError(f'Invalid API response on page {page_index}')

            # Add users from current page
            users_list.extend(response['users'])
            print(f'Page {page_index}: {len(response["users"])} users retrieved')

            # Stop when last page is reached
            if response['lastPage']:
                break

            # Increment page index
            page_index += 1
    return users_list


def export_users_to_csv(users, filename):
    """
    Export the retrieved users to a CSV file.
    """
    if not users:
        print('No users available for CSV export.')
        return

    # Collect all unique field names
    fieldnames = list(dict.fromkeys(key for user in users for key in user.keys()))

    # Write CSV file
    with open(filename, mode='w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')

        # Write column headers
        writer.writeheader()

        # Write user records
        for user in users:
            row = {
                key: (
                    json.dumps(value, ensure_ascii=False)
                    if isinstance(value, (dict, list)) else value
                )
                for key, value in user.items()
            }
            writer.writerow(row)
    print( f'Successfully exported {len(users)} users to {filename}')


if __name__ == '__main__':
    try:
        # Validate configuration
        if not all([ACCESS_TOKEN, CLIENT_ID, ORG_ID, GROUP_NAME]):
            raise ValueError(
                'Missing configuration. Please provide '
                'ACCESS_TOKEN, CLIENT_ID, ORG_ID and GROUP_NAME.'
            )
        print(f'Retrieving users from group: {GROUP_NAME}\n')

        # Retrieve users from Adobe UMAPI
        users = get_users_by_group(GROUP_NAME)
        print(f'\nTotal users retrieved: {len(users)}')

        # Export results to CSV
        export_users_to_csv(users, CSV_FILENAME)

    except (
        requests.exceptions.RequestException, ValueError,RuntimeError, OSError) as e:
        print(f'Error: {e}')
        raise SystemExit(1)
