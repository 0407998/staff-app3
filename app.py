{% extends 'base.html' %}
{% block content %}
<div class="card hero">
  <h1>{{ employee.name }}</h1>
  <p class="muted">{{ employee.role }}{% if employee.phone %} · {{ employee.phone }}{% endif %}</p>
</div>
<div class="stat-grid employee-stats">
  <div class="stat"><span>{{ tr.planned }}</span><strong>{{ comparison.planned }}</strong></div>
  <div class="stat"><span>{{ tr.actual }}</span><strong>{{ comparison.actual }}</strong></div>
  <div class="stat"><span>{{ tr.difference }}</span><strong>{{ comparison.difference }}</strong></div>
  <div class="stat"><span>{{ tr.records }}</span><strong>{{ time_entries|length }}</strong></div>
</div>
<div class="grid three">
  <section class="card">
    <h2>{{ tr.my_tasks }}</h2>
    <div class="list-stack">
      {% for item in tasks %}
      <article class="mini-card">
        <strong>{{ item.title }}</strong>
        <div class="muted small-text">{{ tr.task_due }}: {{ item.due_date or '-' }}</div>
        <div class="muted small-text">{{ tr.status }}: {{ item.status }}</div>
        {% if item.description %}<p>{{ item.description }}</p>{% endif %}
      </article>
      {% else %}
      <p class="muted">{{ tr.no_data }}</p>
      {% endfor %}
    </div>
  </section>
  <section class="card">
    <h2>{{ tr.my_shifts }}</h2>
    <div class="list-stack">
      {% for item in shifts %}
      <article class="mini-card">
        <strong>{{ item.shift_date }}</strong>
        <div class="muted small-text">{{ item.start_time }}–{{ item.end_time }}</div>
        <div class="muted small-text">{{ tr.place }}: {{ item.place or '-' }}</div>
        {% if item.notes %}<p>{{ item.notes }}</p>{% endif %}
      </article>
      {% else %}
      <p class="muted">{{ tr.no_data }}</p>
      {% endfor %}
    </div>
  </section>
  <section class="card">
    <h2>{{ tr.my_time_entries }}</h2>
    <div class="list-stack">
      {% for item in time_entries %}
      <article class="mini-card">
        <strong>{{ item.entry_date }}</strong>
        <div class="muted small-text">{{ item.start_time }}–{{ item.end_time }}</div>
        <div class="muted small-text">{{ tr.hours }}: {{ '%.2f'|format(parse_hours(item.start_time, item.end_time, item.break_minutes)) }}</div>
        {% if item.notes %}<p>{{ item.notes }}</p>{% endif %}
      </article>
      {% else %}
      <p class="muted">{{ tr.no_data }}</p>
      {% endfor %}
    </div>
  </section>
</div>
{% endblock %}
