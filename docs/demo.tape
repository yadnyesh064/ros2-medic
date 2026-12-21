# Record with: vhs docs/demo.tape   (https://github.com/charmbracelet/vhs)
Output docs/demo.gif
Set FontSize 16
Set Width 1100
Set Height 650
Type "ros2 medic check" Enter
Sleep 5s
Type "ros2 medic qos /scan" Enter
Sleep 4s
Type "ros2 medic fix --path ./src" Enter
Sleep 4s
Type "ros2 medic fix --path ./src --apply -y" Enter
Sleep 3s
Type "ros2 medic undo" Enter
Sleep 3s
