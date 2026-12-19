"""analysis — systematic error analysis (brief §10, backlog B-08).

Why this package exists: run records answer "what passed"; they do not answer
"why it failed, is the same failure repeating, and which failures deserve
regression cases". This package adds that loop: import sanitized traces ->
select representative failures -> label with a versioned taxonomy ->
aggregate -> promote the important ones into regression candidates.
"""
