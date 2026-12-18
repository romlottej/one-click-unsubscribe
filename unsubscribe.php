<?php
/* Unsubscribe page. The link in your email is unsubscribe.php?t=CODE (made by unsubscribe.py).
   GET  shows a button. Mail scanners open every link, so a visit alone must not unsubscribe anybody.
   POST records the request. Mail programs send the same thing for their own one-click button (RFC 8058).
   A request is {code, time, how}: no IP address, no cookies. The secret key is not on this server, so the code is
   checked later, by unsubscribe.py collect. */
declare(strict_types=1);
ini_set('display_errors', '0');
umask(0077);

$DIR = dirname(__DIR__) . '/unsubscribe-requests';   // outside the web folder
$CONTACT = '';                                       // e.g. 'hello@example.com', shown if something goes wrong
const MAX_BYTES = 2000000;                           // a flood cannot fill the disk

header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");

function text(mixed $v): string { return is_string($v) ? $v : ''; }
function h(string $s): string { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); }
function record(string $dir, string $code, string $how): bool {
    if (!is_dir($dir) && !@mkdir($dir, 0700, true)) return false;
    $file = $dir . '/requests.jsonl';
    if (is_file($file) && filesize($file) > MAX_BYTES) return false;
    $line = json_encode(['t' => $code, 'time' => gmdate('Y-m-d\TH:i:s\Z'), 'how' => $how]) . "\n";
    return @file_put_contents($file, $line, FILE_APPEND | LOCK_EX) !== false;
}

$code = text($_GET['t'] ?? '') ?: text($_POST['t'] ?? '');
$valid = preg_match('/\A[A-Za-z0-9_-]{4,400}\.[a-f0-9]{32}\z/', $code) === 1;
$state = $valid ? 'ask' : 'bad';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $oneClick = text($_POST['List-Unsubscribe'] ?? '') === 'One-Click';
    $saved = $valid && record($DIR, $code, $oneClick ? 'mail program' : 'page');
    $state = $saved ? 'done' : ($valid ? 'error' : 'bad');
    http_response_code($saved ? 200 : ($valid ? 500 : 400));
    if ($oneClick) { header('Content-Type: text/plain'); exit($saved ? 'ok' : 'error'); }
}
$shown = '';                                         // j••••@example.com, so people see which address it is
$email = $valid ? base64_decode(strtr(explode('.', $code)[0], '-_', '+/'), true) : false;
if ($email !== false && filter_var($email, FILTER_VALIDATE_EMAIL)) {
    [$name, $domain] = explode('@', $email, 2);
    $shown = $name[0] . '••••@' . $domain;
}
$help = $CONTACT !== '' ? ' You can also write to ' . h($CONTACT) . '.' : ' You can also reply to our email.';
?>
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Unsubscribe</title>
<style>
:root { color-scheme: light dark }
body { font: 1.125rem/1.6 system-ui, sans-serif; max-width: 34rem; margin: 15vh auto; padding: 0 1.5rem }
h1 { font-size: 1.75rem; line-height: 1.2 }
button { font: inherit; font-weight: 600; padding: .7em 1.4em; margin-top: .5rem; cursor: pointer }
</style>
</head>
<body>
<main>
<?php if ($state === 'ask'): ?>
<h1>Unsubscribe</h1>
<p>Press the button and we will stop writing to <?= $shown !== '' ? '<b>' . h($shown) . '</b>' : 'you' ?>.</p>
<form method="post" action="?t=<?= h($code) ?>"><button>Unsubscribe</button></form>
<?php elseif ($state === 'done'): ?>
<h1>You are unsubscribed</h1>
<p>We will not write to this address again.</p>
<?php elseif ($state === 'error'): ?>
<h1>That did not work</h1>
<p>We could not save your request. Please try again in a few minutes.<?= $help ?></p>
<?php else: ?>
<h1>This link is incomplete</h1>
<p>Please use the link at the bottom of our email.<?= $help ?></p>
<?php endif; ?>
</main>
</body>
</html>
