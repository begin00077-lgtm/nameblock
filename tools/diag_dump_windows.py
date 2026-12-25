"""DIAGNOSTIC build only: add NameGuardService.dumpWindows() and call it right
before the existing [acc-text] log, so a real incoming call records, for EVERY
visible window: its package name and the text collected from it.

Nothing about the interception decision changes — gatherCallText() still only
returns the window containing 「接听」. This exists purely to answer "can the
accessibility service see the company name shown in the call banner?".

Remove again once the question is answered.
"""
import io
import sys

PATH = sys.argv[1]
MARK = 'DIAG: dump every window'

with io.open(PATH, encoding='utf-8', newline='') as f:
    text = f.read()

if MARK in text:
    print('already patched')
    sys.exit(0)

NL = '\r\n' if '\r\n' in text else '\n'


def L(*lines):
    return ''.join(x + NL for x in lines)


# --- 1. append the dumpWindows method before handleEvent -------------------
anchor = '.method private gatherCallText()Ljava/lang/String;'
if anchor not in text:
    print('ERROR: anchor method not found')
    sys.exit(1)

method = L(
    '.method private dumpWindows()V',
    '    .registers 10',
    '',
    '    # ' + MARK + ' (diagnostic only)',
    '    :try_start_dw',
    '    invoke-virtual {p0}, Lcom/dsh/nameblock/NameGuardService;->getWindows()Ljava/util/List;',
    '',
    '    move-result-object v0',
    '',
    '    if-nez v0, :dw_done',
    '',
    '    invoke-interface {v0}, Ljava/util/List;->iterator()Ljava/util/Iterator;',
    '',
    '    move-result-object v0',
    '',
    '    :dw_loop',
    '    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z',
    '',
    '    move-result v1',
    '',
    '    if-eqz v1, :dw_done',
    '',
    '    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;',
    '',
    '    move-result-object v1',
    '',
    '    check-cast v1, Landroid/view/accessibility/AccessibilityWindowInfo;',
    '',
    '    if-nez v1, :dw_loop',
    '',
    '    # window type',
    '    invoke-virtual {v1}, Landroid/view/accessibility/AccessibilityWindowInfo;->getType()I',
    '',
    '    move-result v2',
    '',
    '    invoke-virtual {v1}, Landroid/view/accessibility/AccessibilityWindowInfo;->getRoot()Landroid/view/accessibility/AccessibilityNodeInfo;',
    '',
    '    move-result-object v3',
    '',
    '    if-nez v3, :dw_loop',
    '',
    '    # package name of the window root',
    '    invoke-virtual {v3}, Landroid/view/accessibility/AccessibilityNodeInfo;->getPackageName()Ljava/lang/CharSequence;',
    '',
    '    move-result-object v4',
    '',
    '    new-instance v5, Ljava/lang/StringBuilder;',
    '',
    '    invoke-direct {v5}, Ljava/lang/StringBuilder;-><init>()V',
    '',
    '    const-string v6, "type="',
    '',
    '    invoke-virtual {v5, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;',
    '',
    '    invoke-virtual {v5, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;',
    '',
    '    const-string v6, " pkg="',
    '',
    '    invoke-virtual {v5, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;',
    '',
    '    invoke-virtual {v5, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/CharSequence;)Ljava/lang/StringBuilder;',
    '',
    '    const-string v6, " text="',
    '',
    '    invoke-virtual {v5, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;',
    '',
    '    new-instance v6, Ljava/lang/StringBuilder;',
    '',
    '    invoke-direct {v6}, Ljava/lang/StringBuilder;-><init>()V',
    '',
    '    const/4 v7, 0x0',
    '',
    '    invoke-direct {p0, v3, v6, v7}, Lcom/dsh/nameblock/NameGuardService;->collect(Landroid/view/accessibility/AccessibilityNodeInfo;Ljava/lang/StringBuilder;I)V',
    '',
    '    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;',
    '',
    '    move-result-object v6',
    '',
    '    const/16 v7, 0xa',
    '',
    '    const/16 v8, 0x7c',
    '',
    '    invoke-virtual {v6, v7, v8}, Ljava/lang/String;->replace(CC)Ljava/lang/String;',
    '',
    '    move-result-object v6',
    '',
    '    invoke-virtual {v5, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;',
    '',
    '    invoke-virtual {v5}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;',
    '',
    '    move-result-object v5',
    '',
    '    const-string v6, "acc-win"',
    '',
    '    invoke-static {p0, v6, v5}, Lcom/dsh/nameblock/Diag;->log(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;)V',
    '',
    '    goto :dw_loop',
    '',
    '    :dw_done',
    '    :try_end_dw',
    '    .catchall {:try_start_dw .. :try_end_dw} :catchall_dw',
    '',
    '    return-void',
    '',
    '    :catchall_dw',
    '    return-void',
    '.end method',
    '',
)

text = text.replace(anchor, method + anchor, 1)

# --- 2. call dumpWindows() right before the [acc-text] log ----------------
old_log = (
    '    const-string v13, "acc-text"' + NL
    + NL
    + '    .line 100' + NL
    + '    invoke-static {v1, v13, v9}, Lcom/dsh/nameblock/Diag;->log(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;)V' + NL
)
new_log = (
    '    const-string v13, "acc-text"' + NL
    + NL
    + '    .line 100' + NL
    + '    invoke-static {v1, v13, v9}, Lcom/dsh/nameblock/Diag;->log(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;)V' + NL
    + NL
    + '    # ' + MARK + ' (diagnostic only, does not affect the decision)' + NL
    + '    invoke-direct {p0}, Lcom/dsh/nameblock/NameGuardService;->dumpWindows()V' + NL
)
if old_log not in text:
    print('ERROR: acc-text log block not found')
    sys.exit(1)
text = text.replace(old_log, new_log, 1)

with io.open(PATH, 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print('added dumpWindows() diagnostic')
