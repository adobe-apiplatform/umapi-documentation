""" 
This script shows how to obtain an access token using the OAuth Server-to-Server workflow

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
https://developer.adobe.com/developer-console/docs/guides/authentication/ServerToServerAuthentication/
"""

import requests

CLIENT_ID = ''
CLIENT_SECRET = ''
URL = 'https://ims-na1.adobelogin.com/ims/token/v3'


def get_authorization():
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "openid,AdobeID,user_management_sdk",
    }
    headers = {
        "Accept": "application/json",
    }
    response = requests.post(URL,headers=headers,data=payload, timeout=30)
    response.raise_for_status()

    return response.json()


if __name__ == "__main__":
    authorization = get_authorization()
    print(authorization)
