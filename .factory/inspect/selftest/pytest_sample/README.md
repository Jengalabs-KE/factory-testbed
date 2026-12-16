A tiny pytest repository for the inspector's self-tests (P01). The self-tests copy it, write `.factory/policy.json` with
`"runner": "pytest"` and the check command of the interpreter that runs them, and plant each case on a head copy.
`div` is wrong on purpose: the hidden check T1 is red until it is fixed.
