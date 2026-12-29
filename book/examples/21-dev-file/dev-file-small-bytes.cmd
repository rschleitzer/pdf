# The file dev-file-small.scaly wrote, as text: every byte that is no
# printing ASCII character shown as a full stop (four in the second line).
LC_ALL=C tr -c '\11\12\40-\176' '.' < dev-file-small.pdf
