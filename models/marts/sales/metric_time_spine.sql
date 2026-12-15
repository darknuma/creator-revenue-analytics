select day::date as date_day
from generate_series(date '2024-01-01', {{ as_of_date() }}, interval 1 day) as d (day)
