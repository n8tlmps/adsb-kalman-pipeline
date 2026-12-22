select *
from {{ ref('data_gaps') }}
where gap_seconds <= 30
    or gap_seconds > 300