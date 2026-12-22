""" 
This script shows how to add a update an existing account in Adobe Admin Console
Does not Apply to AdobeID type of accounts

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
    https://adobe-apiplatform.github.io/umapi-documentation/en/api/ActionsCmds.html
"""


import uuid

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
# identify the user by their existing email in admin console:
EMAIL = ''
# new values:
NEW_USERNAME = ''
NEW_EMAIL = ''
NEW_FIRSTNAME = ''
NEW_LASTNAME = ''
# simulate call or make changes in Admin Console:
IS_TEST = 'true'
#----------------------

# base API endpoint
UMAPI_URL = 'https://usermanagement.adobe.io/v2/usermanagement/action/'
# API retry settings
MAX_RETRIES = 4
TIMEOUT = 120.0
RANDOM_MAX = 5
FIRST_DELAY = 3
RETRY_STATUS_CODES = {429, 502, 503, 504}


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


def update_account(email, newEmail, newUsername, newLirst, newLast):
    with requests.Session() as session:
        url = f"{UMAPI_URL}{ORG_ID}?testOnly={IS_TEST}"
        method = 'POST'
        body = [{'user': email,
                 'requestID': str(uuid.uuid4()),
                 'do': [{'update': {
                            'email': NEW_EMAIL,
                            'username': NEW_USERNAME,
                            'firstname': NEW_FIRSTNAME,
                            'lastname': NEW_LASTNAME
                            }
                       }]
                   }]
            response = make_call(method, url, body=body, session=session)
    return response


if __name__ == '__main__':
    try:
        # Validate configuration
        if not all([ACCESS_TOKEN, CLIENT_ID, ORG_ID, MAIL, 
                    NEW_EMAIL, NEW_USERNAME, NEW_FIRSTNAME, NEW_LASTNAME]):
                    
            raise ValueError(
                'Missing configuration. Please provide '
                'ACCESS_TOKEN, CLIENT_ID, ORG_ID, MAIL,'
            )   'NEW_EMAIL, NEW_USERNAME, NEW_FIRSTNAME, NEW_LASTNAME'
        print(f'Updating existing account "{EMAIL}" using these details:\n'
              f'New email: {NEW_MAIL}'
              f'New First name: {NEW_FIRSTNAME}'
              f'New Last name: {NEW_LASTNAME}'
              f'New Username': {NEW_USERNAME}
             )

        r = update_account(MAIL, NEW_EMAIL, NEW_USERNAME, NEW_FIRSTNAME, NEW_LASTNAME)
        print(f'Server response:\n {r}')

    except (
        requests.exceptions.RequestException, ValueError,RuntimeError, OSError) as e:
        print(f'Error: {e}')
        raise SystemExit(1)
