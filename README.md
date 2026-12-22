# one-click-unsubscribe

An unsubscribe page for people who send their own emails. One PHP file for your website, one Python file for the computer that holds your mailing list. No database and no packages.

- **One click.** No login, no "tell us why", no "are you sure".
- **The button in the mail program works too** (RFC 8058, which Gmail and Yahoo require from bulk senders).
- **A mail scanner cannot unsubscribe people.** Scanners open every link in an email, so opening the page changes nothing. Pressing the button does.
- **It stores little:** the code from the link, the time, and which button was pressed. No cookies, and this page saves no IP address. Your web server may keep its own log.
- **Nobody can unsubscribe somebody else.** Links are signed, and the key never goes to the web server.

## Set up

1. Put `unsubscribe.php` on your website. Needs PHP 8. It saves requests in `unsubscribe-requests/`, one level **above** the web folder, so they cannot be downloaded. Check that your host lets PHP write there.
2. On your own computer (Python 3.10 or newer), make the key once and keep a backup of it:

       python3 unsubscribe.py key

3. Make a link for each address. Put the link at the bottom of the email and the two headers into the message:

       $ export UNSUBSCRIBE_URL=https://example.com/unsubscribe.php
       $ python3 unsubscribe.py link jane@example.com
       https://example.com/unsubscribe.php?t=amFuZUBleGFtcGxlLmNvbQ.5d0c...
       List-Unsubscribe: <https://example.com/unsubscribe.php?t=...>
       List-Unsubscribe-Post: List-Unsubscribe=One-Click

   From Python: `unsubscribe.link(email)` and `unsubscribe.headers(email)`.

4. Regularly, fetch the requests and update your list of blocked addresses:

       scp me@example.com:unsubscribe-requests/requests.jsonl . &&
       python3 unsubscribe.py collect requests.jsonl blocked.txt

5. Before every mailing, leave out everybody in `blocked.txt`.

## Good to know

- The page says "we will not write again" at once, but that only becomes true after steps 4 and 5. Run step 4 every hour or every day, not once a month. If the download fails, it stops with an error. Make sure you get to see that error.
- The address in the link is encoded, not hidden. Whoever has the link can read it.
- The web server cannot check the signature, because it does not have the key. Forged requests are saved and then thrown out in step 4. The file stops growing at 2 MB, so empty it now and then.
- Gmail also needs the two headers to be covered by your DKIM signature. Your mail provider normally does this.
- Keep `blocked.txt`. If you delete it, people who left can end up on your list again.

## Tests

    pip install pytest
    pytest

To test the page as well:

    mkdir -p test/web && cp unsubscribe.php test/web/
    php -S 127.0.0.1:8599 -t test/web &
    PAGE_URL=http://127.0.0.1:8599/unsubscribe.php PAGE_REQUESTS=test/unsubscribe-requests/requests.jsonl pytest

Idea and testing: Bence Gregus. The code was written with Claude Code. MIT licence.
