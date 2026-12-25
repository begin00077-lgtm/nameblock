"""Fix NameGuardService.gatherCallText(): it returned the FIRST window whose
text contained "接听" and dropped every other window, so the ColorOS
incoming-call banner (which carries the company name, e.g.
「重庆语花印传媒有限公司」) never reached the keyword matcher.

Minimal change, register-safe:
  * frame grows .registers 6 -> 7, so `this` moves from v5 to v6
  * v0 = accumulator StringBuilder
  * v5 = the "|" separator (was clobbering `this` in the first attempt, which
    made the verifier reject the class with a VerifyError)
  * the early `return-object v2` becomes append + goto :cond_d

Idempotent via the marker comment.
"""
import io
import sys

PATH = sys.argv[1]
MARK = 'accumulate ALL windows'

with io.open(PATH, encoding='utf-8', newline='') as f:
    text = f.read()

if MARK in text:
    print('already patched')
    sys.exit(0)

NL = '\r\n' if '\r\n' in text else '\n'

i = text.find('.method private gatherCallText()Ljava/lang/String;')
if i < 0:
    print('ERROR: gatherCallText not found')
    sys.exit(1)
j = text.find('.end method', i)
body = text[i:j]


def rep(old, new, what):
    global body
    if old not in body:
        print('ERROR: %s not found' % what)
        sys.exit(1)
    body = body.replace(old, new, 1)


# 1) header: widen frame, init accumulator
rep(
    '.method private gatherCallText()Ljava/lang/String;' + NL
    + '    .registers 6' + NL,
    '.method private gatherCallText()Ljava/lang/String;' + NL
    + '    .registers 7' + NL,
    'method header')

rep(
    '    const-string v0, ""' + NL,
    '    # ' + MARK + ' (this==v6 now; the banner is its own window)' + NL
    + '    new-instance v0, Ljava/lang/StringBuilder;' + NL
    + NL
    + '    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V' + NL,
    'accumulator init')

# 2) null-windows early return -> return accumulator text
rep(
    '    if-nez v1, :cond_9' + NL
    + NL
    + '    return-object v0' + NL,
    '    if-nez v1, :cond_9' + NL
    + NL
    + '    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;' + NL
    + NL
    + '    move-result-object v0' + NL
    + NL
    + '    return-object v0' + NL,
    'null-windows return')

# 3) early return -> accumulate then loop
rep(
    '    if-eqz v3, :cond_d' + NL
    + NL
    + '    return-object v2' + NL,
    '    invoke-virtual {v0, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;' + NL
    + NL
    + '    const-string v5, "|"' + NL
    + NL
    + '    invoke-virtual {v0, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;' + NL
    + NL
    + '    goto :cond_d' + NL,
    'early return')

# 4) final return -> return accumulator text
rep(
    '    :catchall_39' + NL
    + '    :cond_39' + NL
    + '    return-object v0' + NL,
    '    :catchall_39' + NL
    + '    :cond_39' + NL
    + '    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;' + NL
    + NL
    + '    move-result-object v0' + NL
    + NL
    + '    return-object v0' + NL,
    'final return')

text = text[:i] + body + text[j:]

with io.open(PATH, 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print('patched gatherCallText (.registers 7, separator in v5)')
