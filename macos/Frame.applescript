on run
    set resourcesPath to POSIX path of (path to resource "Frame")
    set logPath to (POSIX path of (path to home folder)) & "Library/Logs/Frame.log"
    try
        do shell script "umask 077; mkdir -p ~/Library/Logs && touch " & quoted form of logPath
        do shell script "/usr/bin/nohup /bin/sh " & quoted form of resourcesPath & " </dev/null >>" & quoted form of logPath & " 2>&1 &"
    on error reason
        display alert "Frame không thể khởi động" message reason
    end try
end run
