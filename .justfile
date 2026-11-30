set quiet := true
module := "gmacli"


run *ARGS:
  python -m {{module}} {{ARGS}}

fmt:
  black {{module}}
  isort {{module}}

# TODO: bump command
