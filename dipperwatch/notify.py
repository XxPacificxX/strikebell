"""Windows notifications. Other systems get the console and the dashboard log."""
import os
import subprocess
import sys

from . import config

TOAST = r"""
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1)
$n=$x.GetElementsByTagName('text')
[void]$n.Item(0).AppendChild($x.CreateTextNode($env:DIPPERWATCH_MSG))
$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""


def notify(messages):
    for msg in messages:
        print("ALERT:", msg, flush=True)
        if sys.platform != "win32" or not config.TOASTS:
            continue
        try:  # the text travels as an environment variable, never as script
            subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", TOAST],
                             env={**os.environ, "DIPPERWATCH_MSG": msg}, creationflags=0x08000000)
        except OSError as e:
            print("Could not show a notification:", e, flush=True)
