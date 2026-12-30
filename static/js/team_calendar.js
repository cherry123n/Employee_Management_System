(function () {
  const grid = document.getElementById('calendar');
  const title = document.getElementById('cal-title');
  const info = document.getElementById('cal-info');
  const apiUrl = grid.dataset.apiUrl;
  const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  const now = new Date();
  let year = now.getFullYear();
  let month = now.getMonth() + 1;

  function pad(number) {
    return String(number).padStart(2, '0');
  }

  const todayIso = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function render(data) {
    title.textContent = data.month_name + ' ' + data.year;

    if (data.department) {
      info.textContent = 'Department: ' + data.department +
        '   |   Team size: ' + data.headcount +
        '   |   Minimum present: ' + data.min_present;
    } else {
      info.textContent = 'You are not assigned to a department yet, so team availability is not shown.';
    }

    grid.replaceChildren();

    weekdays.forEach(function (name) {
      grid.appendChild(el('div', 'cal-head', name));
    });

    for (let i = 0; i < data.first_weekday; i++) {
      grid.appendChild(el('div', 'cal-cell cal-empty'));
    }

    data.days.forEach(function (day) {
      const cell = el('div', 'cal-cell cal-' + day.status);
      if (day.date === todayIso) cell.classList.add('cal-today');
      if (day.blackout) cell.classList.add('cal-has-blackout');

      cell.appendChild(el('div', 'cal-day', day.day));

      if (day.holiday) {
        cell.appendChild(el('div', 'cal-tag cal-tag-holiday', day.holiday));
      }
      if (day.blackout) {
        cell.appendChild(el('div', 'cal-tag cal-tag-blackout', 'No leave: ' + day.blackout));
      }

      day.on_leave.slice(0, 2).forEach(function (name) {
        cell.appendChild(el('div', 'cal-name', name));
      });
      if (day.on_leave.length > 2) {
        cell.appendChild(el('div', 'cal-name cal-more', '+' + (day.on_leave.length - 2) + ' more'));
      }

      if (day.on_leave.length > 0 && day.available !== null) {
        cell.appendChild(el('div', 'cal-avail', day.available + '/' + data.headcount + ' available'));
        cell.title = 'On leave: ' + day.on_leave.join(', ');
      }

      grid.appendChild(cell);
    });
  }

  function load() {
    title.textContent = 'Loading...';
    fetch(apiUrl + '?year=' + year + '&month=' + month, {
      headers: { 'Accept': 'application/json' },
      credentials: 'same-origin',
    })
      .then(function (response) {
        if (!response.ok) throw new Error('Request failed');
        return response.json();
      })
      .then(render)
      .catch(function () {
        title.textContent = 'Could not load the calendar';
      });
  }

  document.getElementById('cal-prev').addEventListener('click', function () {
    month -= 1;
    if (month < 1) {
      month = 12;
      year -= 1;
    }
    load();
  });

  document.getElementById('cal-next').addEventListener('click', function () {
    month += 1;
    if (month > 12) {
      month = 1;
      year += 1;
    }
    load();
  });

  document.getElementById('cal-today').addEventListener('click', function () {
    year = now.getFullYear();
    month = now.getMonth() + 1;
    load();
  });

  load();
})();