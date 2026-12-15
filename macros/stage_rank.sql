{% macro stage_rank(column) %}
case {{ column }} when 'lead' then 1 when 'qualified' then 2 when 'demo' then 3
    when 'proposal' then 4 when 'negotiation' then 5 when 'closed_won' then 6
    when 'closed_lost' then 0 end
{% endmacro %}
