# On a slow computer, the taskbar could crash while it started: Qt 6.10.2 tidies its memory in slices of 5 milliseconds, and
# when the first slice was over before it began, it went on with half of it missing. With 10 seconds, that can't happen, and
# the pauses are no longer. Not 0: in this version that has a mistake of its own, and crashes more.
# This file can go, and the same setting in /etc/sddm.conf.d/zz-vatayana.conf and in sign-in-screen, once Ubuntu has Qt 6.10.3
# or newer, or puts "QtQml: Run GC step at least once on every transition" into its libqt6qml6. The lock screen gets it from the session.
export QV4_GC_TIMELIMIT=10000
