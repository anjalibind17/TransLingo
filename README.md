# TransLingo

Multi-user, one-to-one chat with a Python backend and a SQLite database.

## Run locally

From this directory, use Python 3.11 or newer with SQLite and scrypt support.

```powershell
python server.py
```

Open http://127.0.0.1:8000 and choose **Create an account**. Stop the server with Ctrl+C. The backend serves the files in dist and creates chat.sqlite3 beside server.py. A static web server alone cannot run the app.

### Test on a phone

Connect the PC and phone to the same trusted Wi-Fi. In PowerShell run `ipconfig` and find the Wi-Fi adapter's IPv4 address. From the project directory run `python server.py --lan 192.168.1.25` with your PC's address in place of the example. Open the printed address in the phone browser. Stop with Ctrl+C.

This opt-in mode serves the same database over HTTP to devices that can reach that address. Use test accounts and a trusted network. The standard command stays local to the PC.

## Configure email delivery

Copy `smtp.example.toml` to `smtp.toml` beside server.py. Enter your mail provider's SMTP host, port, authorized sender address, username and SMTP app password in that local file. Keep credentials private. Port 465 uses TLS from the start. Other ports such as 587 use STARTTLS. Settings are read for each send.

Only sign-up sends a six-digit email OTP. Codes expire after five minutes and allow five attempts. Resending is available after 20 seconds. Contacts see the public username, not the email address.

Sign in with the registered email and password. Older accounts without an email can use their original username and password. Neither sign-in method needs SMTP.

## Try two accounts

1. Open the app in a normal window and a private window, or use separate browser profiles. Tabs in the same profile share a session.
2. Create a different account in each window. Select English for one and Hindi for the other.
3. In **Contacts**, enter the other username and send an invitation. Accept it under **Contacts** in the second window.
4. Send a quick phrase. The receiving window checks for updates about every two seconds. Each account sees one version of sent and received messages in its selected language. If translation is unavailable, a localized notice appears instead.
5. Select the profile avatar to change languages or sign out. Blocking a contact hides the conversation for both accounts and prevents further contact. There is no unblock control.

## Online translation

The chat language picker uses a local snapshot of the 249 target codes listed at https://translate.googleapis.com/translate_a/l?client=gtx&hl=en plus Hinglish. The public demo and quick phrases cover six languages. Individual pairs can vary in quality and availability.

In each chat, both people must select **Set up Google translation → Allow for this chat**. If the button says **Waiting for approval**, the other person still needs to allow it. Changing your own language does not change the other person’s settings. After both approvals, browsers send free-form messages from that conversation, including past messages and previews, directly to Google for auto-detection and translation. Google receives the text and client IP. The browser omits cookies and referrers. When enabled, automatic detection applies to all messages with letters, even when the sender’s chosen language matches the target. Built-in phrases and browser models are fallbacks. Use **Retry translation** if a request fails. Hinglish uses Hindi romanization. Romanized Hindi may pass through English for Devanagari output.

Either participant can turn this off in Translation settings. Changes reach the other browser on its next successful sync. Cancelling requests cannot retract previously sent text. The unofficial Google endpoint can change, throttle or fail. Browser models and local phrases remain available as fallbacks. Avoid sensitive content. Reload the PythonAnywhere web app after pulling changes to apply the consent table, asset list and network policy.

## Stories

Choose **+ Add story** under Messages or open **Stories** and select **Add story**. Tap a contact in the story row to start with their first unseen update. A teal ring marks unseen stories. Write up to 280 characters, choose a background, or attach a JPG, PNG or WebP photo up to 12 MB. Photos are resized and converted to JPEG in your browser. Stories are visible to your current accepted contacts for 24 hours. Each author can have up to 20 active stories.

Opening a story records one view per account. Only its author can see the viewer list or delete it. Blocking a contact removes access. The server rejects expired stories immediately and cleans up expired content and viewer records every minute while running.

## Password recovery

Select **Forgot password?** and enter your registered email. Open the single-use link on the computer running TransLingo within 15 minutes. Only the newest link works. Enter your new password twice. Changing the password signs out all sessions.

## Deleting messages

Right-click a message or a conversation in the Messages list. **Delete for me** removes the selected message or conversation history from your account. **Delete for everyone** removes only messages you sent from both accounts. Confirm the action to apply it. New messages arriving after you open the menu are kept. Open **Contacts** to restart a cleared chat.

## Scope

This development server binds only to the local computer. Messages are stored in plain text and are not end-to-end encrypted. Keep the database private. For public deployment, use a production server with HTTPS, secure cookies, abuse prevention, reporting, backups, and retention controls. The current client fetches full history on changes and is intended for small conversations.

## Tests

Run the HTTP integration test against a temporary database with `python -m unittest`. For the optional interface test with a simulated DOM and mocked API, use Node 22 and run the following from this directory.

```powershell
npm install --no-save --no-package-lock --ignore-scripts jsdom@26
node --test test_ui.cjs
```
