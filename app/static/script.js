const $ = (selector) => document.querySelector(selector);
const role = document.body.dataset.role;
const message = $("#message");
const admin = $("#admin");
const statusNames = {
  active: "Активен",
  draft: "Черновик",
  archived: "В архиве",
  completed: "Завершено",
  cancelled: "Отменено",
};
const price = (value) => Number(value).toLocaleString("ru-RU") + " ₽";

// Экранируем текст из базы перед вставкой в разметку.
function esc(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}

let timer;
function notify(text, error = false) {
  clearTimeout(timer);
  message.textContent = text;
  message.hidden = false;
  message.classList.toggle("error", error);
  timer = setTimeout(() => (message.hidden = true), error ? 10000 : 4500);
}

async function api(path, method = "GET", data) {
  const file = data instanceof FormData;
  const result = await fetch(path, {
    method,
    headers: file ? {} : { "Content-Type": "application/json" },
    body: file ? data : JSON.stringify(data),
  });
  if (!result.ok) {
    const errors = {
      400: "Проверьте формат файла, кодировку UTF-8 и заголовки столбцов.",
      401:
        path === "/auth/login"
          ? "Неверный логин или пароль"
          : "Сессия истекла. Войдите заново.",
      403: "Недостаточно прав для этого действия.",
      404: "Не удалось найти запись. Возможно, она удалена.",
      409:
        path === "/auth/register"
          ? "Логин уже занят"
          : path.includes("lessons")
            ? "Номер урока уже использован. Выберите другой."
            : "Проверьте статус курса и записи.",
      422: "Проверьте заполнение полей, длину текста и диапазон чисел.",
    };
    throw new Error(
      errors[result.status] || "Не удалось выполнить запрос. Попробуйте позже.",
    );
  }
  return result.json();
}

async function run(task, button) {
  if (button) button.disabled = true;
  try {
    await task();
  } catch (error) {
    notify(
      error instanceof TypeError
        ? "Не удалось загрузить данные. Проверьте соединение."
        : error.message,
      true,
    );
  } finally {
    if (button) button.disabled = false;
  }
}

function button(action, label, id = "", style = "soft") {
  return `<button type="button" data-action="${action}" data-id="${id}" class="${style}">${label}</button>`;
}

function exam(name) {
  return name.match(/ЕГЭ|ОГЭ/i)?.[0].toUpperCase() || "Курс";
}

function card(c, body) {
  const icons = [
    [/математ/i, "π"],
    [/русск/i, "Аа"],
    [/информат/i, "</>"],
    [/физик/i, "⚛"],
    [/обществ/i, "§"],
  ];
  const symbol = icons.find(([pattern]) => pattern.test(c.name))?.[1] || "✦";
  const index = c.course_id - 1;
  return `<article class="card tone${index % 3}">
    <div class="section"><strong class="badge">${exam(c.name)}</strong><b class="symbol">${esc(symbol)}</b></div>
    <h3>${esc(c.name)}</h3><p>${esc(c.description)}</p>${body}</article>`;
}

async function catalog() {
  $("#courses").textContent = "";
  const courses = await api("/courses");
  function draw() {
    const filter = $("[data-exam][aria-pressed=true]").dataset.exam;
    const query = $("input[type=search]")?.value.trim().toLowerCase() || "";
    const matches = courses.filter(
      (c) =>
        (filter === "Все" || exam(c.name) === filter) &&
        c.name.toLowerCase().includes(query),
    );
    $("#courses").innerHTML =
      matches
        .map((c) =>
          card(
            c,
            `<a class="section more" href="/catalog/${c.course_id}">${price(c.price)} <span>Подробнее →</span></a>`,
          ),
        )
        .join("") || "Курсы не найдены";
  }
  document.querySelectorAll("[data-exam]").forEach(
    (b) =>
      (b.onclick = () => {
        $("[data-exam][aria-pressed=true]").setAttribute(
          "aria-pressed",
          "false",
        );
        b.setAttribute("aria-pressed", "true");
        draw();
      }),
  );
  $("input[type=search]")?.addEventListener("input", draw);
  draw();
}

async function detail() {
  const target = $("#course");
  const id = Number(target.dataset.id);
  target.textContent = "";
  const c = await api("/courses/" + id);
  let action =
    '<a class="btn" href="/login?course=' + id + '">Войти и записаться</a>';
  if (role === "student") {
    const enrolled = (await api("/students/my-courses")).some(
      (row) => row.course_id === id,
    );
    action = enrolled
      ? '<a class="btn" href="/account">Перейти к моим курсам</a>'
      : button("enroll", "Записаться на курс", id, "");
  }
  if (role === "admin")
    action = '<a class="btn" href="/manage">Управление курсами</a>';
  target.innerHTML = `<h2>${esc(c.name)}</h2><p class="content">${esc(c.description)}</p><div class="row"><h3>${price(c.price)}</h3>${action}</div>`;
}

async function mine() {
  const courses = await api("/students/my-courses");
  $("#lessons").replaceChildren();
  $("#mine").innerHTML =
    courses
      .map((c) =>
        card(
          c,
          `<div class="row">${button("study", "Уроки", c.course_id, "")}${c.status === "active" ? button("cancel", "Отменить запись", c.enrollment_id) : "Завершено"}</div>`,
        ),
      )
      .join("") || "Пока нет записей на курсы.";
}

async function study(id) {
  const rows = await api("/students/courses/" + id + "/lessons");
  $("#lessons").innerHTML =
    "<h2>Уроки</h2>" +
    (rows
      .map(
        (l) =>
          `<button class="lesson" data-action="read" data-id="${l.lesson_id}">${l.order_num}. ${esc(l.name)} →</button>`,
      )
      .join("") || "Уроки пока не опубликованы.") +
    '<div id="reading"></div>';
  $("#lessons").scrollIntoView();
}

// Панель администратора
let courses = [],
  subjects = [],
  lessons = [],
  courseId;
function table(head, rows) {
  return `<div class="scroll"><table><thead><tr>${head.map((h) => "<th>" + h + "</th>").join("")}</tr></thead>
  <tbody>${rows.map((row) => "<tr>" + row.map((cell) => "<td>" + cell + "</td>").join("") + "</tr>").join("")}</tbody></table>${rows.length ? "" : "<p>Записей пока нет</p>"}</div>`;
}

function options(pairs, value) {
  return pairs
    .map(
      ([key, label]) =>
        `<option value="${key}" ${key === value ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
}

async function view(name) {
  document
    .querySelectorAll("[data-view]")
    .forEach((b) => b.setAttribute("aria-pressed", b.dataset.view === name));
  if (name === "students") {
    const rows = await api("/admin/students");
    admin.innerHTML = table(
      ["Имя", "Логин", "Класс"],
      rows.map((s) => [esc(s.name), esc(s.login), s.class_num]),
    );
  } else if (name === "enrollments") {
    const rows = await api("/admin/enrollments");
    admin.innerHTML = table(
      ["Ученик", "Курс", "Дата", "Статус"],
      rows.map((r) => [
        esc(r.student_name),
        esc(r.course_name),
        new Date(r.enrolled_at).toLocaleDateString("ru"),
        `<form class="row" data-kind="status" data-id="${r.enrollment_id}"><select aria-label="Статус записи" name="status">${options(
          [
            ["active", "Активна"],
            ["completed", "Завершена"],
            ["cancelled", "Отменена"],
          ],
          r.status,
        )}</select><button>Сохранить</button></form>`,
      ]),
    );
  } else if (name === "import") {
    admin.innerHTML = `<form class="panel" data-kind="import"><h3>Импорт курсов</h3>
    <p>CSV в UTF-8, разделитель — запятая. Заголовок первой строки:</p>
    <code>name,subject_id,description,price,status</code>
    <p>Статусы: active — активен, draft — черновик, archived — архив.</p>
    <p>Коды предметов: ${subjects.map((s) => s.subject_id + " — " + esc(s.name)).join(", ")}</p>
    <input aria-label="Файл CSV" type="file" name="file" accept=".csv" required><button>Импортировать</button><output></output></form>`;
  } else {
    courses = await api("/courses/admin/all");
    admin.innerHTML =
      button("edit", "+ Создать курс", "", "") +
      table(
        ["Курс", "Цена", "Статус", "Действия"],
        courses.map((c) => [
          esc(c.name),
          price(c.price),
          statusNames[c.status],
          '<div class="row">' +
            button("edit", "Изменить", c.course_id) +
            button("lessons", "Уроки", c.course_id) +
            button("delete", "Удалить", c.course_id, "danger") +
            "</div>",
        ]),
      );
  }
}

async function lessonList(id) {
  courseId = id;
  lessons = await api("/admin/courses/" + id + "/lessons");
  admin.innerHTML =
    `<h3>${esc(courses.find((c) => c.course_id === id).name)}</h3>` +
    button("lesson", "+ Добавить урок", "", "") +
    table(
      ["№", "Название", "Действия"],
      lessons.map((l) => [
        l.order_num,
        esc(l.name),
        button("lesson", "Изменить", l.lesson_id) +
          button("remove", "Удалить", l.lesson_id, "danger"),
      ]),
    );
}

function editor(kind, id) {
  const lesson = kind === "lesson";
  const item =
    (lesson
      ? lessons.find((l) => l.lesson_id === id)
      : courses.find((c) => c.course_id === id)) || {};
  const fields = lesson
    ? `
    <label>Номер урока<input name="order_num" type="number" min="1" max="32767" required value="${item.order_num || ""}"></label>
    <label>Содержание<textarea name="content" required>${esc(item.content)}</textarea></label>`
    : `
    <label>Предмет<select name="subject_id" required>${options(
      subjects.map((s) => [s.subject_id, s.name]),
      item.subject_id,
    )}</select></label>
    <label>Описание<textarea name="description" required>${esc(item.description)}</textarea></label>
    <label>Цена, ₽<input name="price" type="number" min="0" max="99999999.99" step="0.01" required value="${esc(item.price)}"></label>
    <label>Статус<select name="status">${options(
      ["draft", "active", "archived"].map((s) => [s, statusNames[s]]),
      item.status,
    )}</select></label>`;
  admin.innerHTML = `<form class="panel" data-kind="${kind}" data-id="${id}">
    <h3>${id ? "Изменить" : "Создать"} ${lesson ? "урок" : "курс"}</h3>
    <label>Название<input name="name" minlength="3" maxlength="100" required value="${esc(item.name)}"></label>
    ${fields}<div class="row"><button>Сохранить</button>${button(lesson ? "lessons" : "back", "Отмена", courseId)}</div></form>`;
}

async function action(name, id) {
  switch (name) {
    case "logout":
      await api("/auth/logout", "POST");
      location.assign("/");
      break;
    case "enroll":
      await api("/students/enroll", "POST", { course_id: id });
      notify("Вы записались на курс");
      await detail();
      break;
    case "cancel":
      if (confirm("Отменить запись на курс?")) {
        await api("/students/enrollments/" + id + "/cancel", "POST");
        await mine();
        notify("Запись отменена");
      }
      break;
    case "study":
      await study(id);
      break;
    case "read": {
      const l = await api("/students/lessons/" + id);
      $("#reading").innerHTML =
        `<article class="panel"><h3>${esc(l.name)}</h3><p class="content">${esc(l.content)}</p></article>`;
      $("#reading").scrollIntoView();
      break;
    }
    case "back":
      await view("courses");
      break;
    case "edit":
    case "lesson":
      editor(name, id);
      break;
    case "lessons":
      await lessonList(id);
      break;
    case "delete":
    case "remove":
      if (confirm("Удалить " + (name === "delete" ? "курс" : "урок") + "?")) {
        await api(
          (name === "delete" ? "/courses/" : "/admin/lessons/") + id,
          "DELETE",
        );
        if (name === "delete") await view("courses");
        else await lessonList(courseId);
        notify("Удалено");
      }
  }
}

async function submit(form) {
  const data = new FormData(form);
  const body = Object.fromEntries(data);
  const { kind, id } = form.dataset;
  if (form.id === "auth") {
    if (body.class_num) await api("/auth/register", "POST", body);
    const user = await api("/auth/login", "POST", {
      login: body.login,
      password: body.password,
    });
    const course = Number(new URLSearchParams(location.search).get("course"));
    location.assign(
      user.role === "admin"
        ? "/manage"
        : course
          ? "/catalog/" + course
          : "/account",
    );
  } else if (kind === "import") {
    const result = await api("/admin/import-courses", "POST", data);
    form.reset();
    form.querySelector("output").textContent =
      "Добавлено курсов: " +
      result.imported +
      ". " +
      result.errors
        .map(
          (e) =>
            "Строка " +
            e.row +
            ": " +
            (e.error.includes("Subject")
              ? "предмет не найден"
              : "проверьте данные"),
        )
        .join(". ");
  } else if (kind === "status") {
    await api("/admin/enrollments/" + id, "PUT", body);
    notify("Статус сохранён");
  } else {
    const lesson = kind === "lesson";
    if (lesson) body.course_id = courseId;
    const path = lesson ? "/admin/lessons" : "/courses";
    await api(
      path + (Number(id) ? "/" + id : ""),
      Number(id) ? "PUT" : "POST",
      body,
    );
    if (lesson) await lessonList(courseId);
    else await view("courses");
    notify("Изменения сохранены");
  }
}

document.addEventListener("click", (event) => {
  const b = event.target.closest("button");
  if (!b) return;
  if (b.dataset.action)
    run(() => action(b.dataset.action, Number(b.dataset.id)), b);
  if (b.dataset.view) run(() => view(b.dataset.view), b);
});
document.addEventListener("submit", (event) => {
  event.preventDefault();
  run(() => submit(event.target), event.submitter);
});
run(async () => {
  if ($("#courses")) await catalog();
  if ($("#course")) await detail();
  if ($("#mine")) await mine();
  if (admin) {
    subjects = await api("/admin/subjects");
    await view("courses");
  }
  if ($("#auth")) $("#auth a").search = location.search;
});
