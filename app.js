let db = { subjects: {}, courses: [], users: [], enrollments: [], session: null };
let ui = { subject: "ai", level: "all", sort: "popular", page: 1, perPage: 6, activeCourseId: null };

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed: ${response.status}`);
  db = payload;
  return payload;
}

async function loadState() {
  try {
    await api("/api/state");
    renderAll();
  } catch (error) {
    showToast(error.message);
    $("#welcomeTitle").textContent = "MongoDB is not connected.";
    $("#welcomeCopy").textContent = "Start MongoDB, then run python server.py and refresh this page.";
  }
}

function currentUser() {
  return db.users.find((user) => user.id === db.session) || null;
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.setTimeout(() => toast.classList.remove("is-visible"), 3000);
}

function openModal(id) {
  $(id).classList.remove("is-hidden");
}

function closeModals() {
  $$(".modal-backdrop").forEach((modal) => modal.classList.add("is-hidden"));
}

function setAuthMode(mode) {
  const isSignup = mode === "signup";
  $("#authTitle").textContent = isSignup ? "Create your student account" : "Enter your ID and password";
  $("#authCopy").textContent = isSignup
    ? "Sign up to enroll in courses and save your progress in MongoDB."
    : "Credentials are checked against MongoDB users.";
  $("#loginForm").classList.toggle("is-hidden", isSignup);
  $("#signupForm").classList.toggle("is-hidden", !isSignup);
  $("#loginError").textContent = "";
  $("#signupError").textContent = "";
  $$("[data-auth-mode]").forEach((button) => button.classList.toggle("is-active", button.dataset.authMode === mode));
}

function getEnrollment(courseId, userId = currentUser()?.id) {
  return db.enrollments.find((item) => item.userId === userId && item.courseId === courseId);
}

function updateHero() {
  const subject = db.subjects[ui.subject] || db.subjects.ai;
  if (!subject) return;
  $("#heroBadge").textContent = subject.badge;
  $("#heroTitle").textContent = subject.title;
  $("#heroText").textContent = subject.text;
  $("#heroImage").src = subject.image;
  const subjectCourses = db.courses.filter((course) => course.subject === ui.subject);
  $("#heroCourseCount").textContent = `${subjectCourses.length} courses`;
  $("#heroHours").textContent = `${subjectCourses.reduce((sum, course) => sum + Number(course.duration), 0)} hours`;
}

function getVisibleCourses() {
  const query = $("#courseSearch").value.trim().toLowerCase();
  let visible = db.courses.filter((course) => course.subject === ui.subject);
  if (ui.level !== "all") visible = visible.filter((course) => course.level === ui.level);
  if (query) {
    visible = db.courses.filter((course) =>
      [course.title, course.category, course.level, course.summary].join(" ").toLowerCase().includes(query)
    );
  }
  if (ui.sort === "duration") visible = [...visible].sort((a, b) => Number(a.duration) - Number(b.duration));
  if (ui.sort === "rating") visible = [...visible].sort((a, b) => Number(b.rating) - Number(a.rating));
  if (ui.sort === "popular") visible = [...visible].sort((a, b) => Number(Boolean(b.tag)) - Number(Boolean(a.tag)));
  return visible;
}

function renderCourses() {
  const visible = getVisibleCourses();
  const maxPage = Math.max(1, Math.ceil(visible.length / ui.perPage));
  ui.page = Math.min(ui.page, maxPage);
  const pageItems = visible.slice((ui.page - 1) * ui.perPage, ui.page * ui.perPage);
  $("#resultCount").textContent = visible.length;

  $("#courseGrid").innerHTML = pageItems
    .map((course) => {
      const enrollment = getEnrollment(course.id);
      return `
        <article class="course-card">
          <div class="course-image">
            <img src="${course.image}" alt="${course.title} course preview" />
            ${course.tag ? `<span class="course-tag">${course.tag}</span>` : ""}
          </div>
          <div class="course-body">
            <span class="course-category">${course.category}</span>
            <h3>${course.title}</h3>
            <p>${course.summary}</p>
            ${enrollment ? `<div class="enrolled-progress"><span style="width:${enrollment.progress}%"></span></div>` : ""}
            <div class="course-footer">
              <span>${course.duration} Hours</span>
              <span>${Number(course.rating).toFixed(1)} Rating</span>
            </div>
            <div class="course-actions">
              <button class="${enrollment ? "" : "primary-mini"}" type="button" data-enroll="${course.id}">
                ${enrollment ? "Enrolled" : "Enroll Rs 399"}
              </button>
              <button type="button" data-open-course="${course.id}">${enrollment ? "Open Course" : "Preview"}</button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");

  $$("[data-page]").forEach((button) => button.classList.toggle("is-active", Number(button.dataset.page) === ui.page));
}

function renderShell() {
  const user = currentUser();
  $("#authButton").textContent = user ? `${user.name} (${user.role})` : "Sign In";
  $("#authButton").classList.toggle("is-hidden", Boolean(user));
  $("#logoutButton").classList.toggle("is-hidden", !user);
  $("#dashboardMode").textContent = user?.role === "admin" ? "Admin Dashboard" : "Student Dashboard";
  $("#statTiles").classList.toggle("is-hidden", !user || user.role === "admin");
  $("#loginGate").classList.toggle("is-hidden", Boolean(user));
  $("#studentDashboard").classList.toggle("is-hidden", !user || user.role === "admin");
  $("#adminPanel").classList.toggle("is-hidden", user?.role !== "admin");
  if (!user) {
    $("#welcomeTitle").textContent = "Sign in to start learning.";
    $("#welcomeCopy").textContent = "Your progress is private. Sign in as a student to view enrolled courses, XP, streaks, and certificates.";
  } else if (user.role === "student") {
    $("#welcomeTitle").textContent = `Welcome back, ${user.name}.`;
    $("#welcomeCopy").textContent = "Enroll in courses, complete lessons, earn XP, and unlock certificates.";
  } else {
    $("#welcomeTitle").textContent = `Welcome, ${user.name}.`;
    $("#welcomeCopy").textContent = "MongoDB is storing courses, users, enrollments, and progress.";
  }
}

function renderStudentDashboard() {
  const user = currentUser();
  const enrollments = user ? db.enrollments.filter((item) => item.userId === user.id) : [];
  const active = enrollments[0];
  const course = active ? db.courses.find((item) => item.id === active.courseId) : null;
  const avg = enrollments.length ? Math.round(enrollments.reduce((sum, item) => sum + item.progress, 0) / enrollments.length) : 0;

  $("#xpValue").textContent = user ? Number(user.xp || 0).toLocaleString("en-IN") : "0";
  $("#streakValue").textContent = user ? user.streak || 0 : "0";
  $("#resumePercent").textContent = `${avg}%`;
  $("#weeklyScore").textContent = `${Math.min(100, avg + 15)}%`;
  $("#ringProgress").style.strokeDashoffset = String(295 * (1 - avg / 100));

  if (course) {
    ui.activeCourseId = course.id;
    $("#activeStatus").textContent = active.progress >= 100 ? "Completed" : "In Progress";
    $("#activeModule").textContent = `Next: Module ${Math.min(active.completedLessons + 1, course.lessons.length)} of ${course.lessons.length}`;
    $("#activeLessonTitle").textContent = course.title;
    $("#activeLessonMeta").textContent = `${active.progress}% complete. Continue lessons to unlock your certificate.`;
  } else {
    ui.activeCourseId = null;
    $("#activeStatus").textContent = "No active course";
    $("#activeModule").textContent = "Enroll in a course to begin";
    $("#activeLessonTitle").textContent = "Your next lesson appears here";
    $("#activeLessonMeta").textContent = "Once enrolled, you can open the course, complete lessons, and earn XP.";
  }

  $("#enrolledGrid").innerHTML = enrollments.length
    ? enrollments
        .map((enrollment) => {
          const enrolledCourse = db.courses.find((item) => item.id === enrollment.courseId);
          if (!enrolledCourse) return "";
          return `
            <article class="enrolled-card">
              <img src="${enrolledCourse.image}" alt="${enrolledCourse.title}" />
              <div>
                <h3>${enrolledCourse.title}</h3>
                <p>${enrolledCourse.duration}h - ${enrolledCourse.level} - ${enrollment.progress}% complete</p>
                <div class="enrolled-progress"><span style="width:${enrollment.progress}%"></span></div>
                <button class="ghost-outline" type="button" data-open-course="${enrolledCourse.id}">Open Course</button>
              </div>
            </article>
          `;
        })
        .join("")
    : `<div class="empty-state">No enrollments yet. Browse courses and click Enroll Rs 399.</div>`;

  updateQuestState();
}

function updateQuestState() {
  const user = currentUser();
  const enrollments = user ? db.enrollments.filter((item) => item.userId === user.id) : [];
  const questState = {
    enroll: enrollments.length > 0,
    lesson: enrollments.some((item) => item.completedLessons > 0),
    progress: enrollments.some((item) => item.progress >= 50),
  };
  let done = 0;
  $$("[data-quest]").forEach((box) => {
    box.checked = Boolean(questState[box.dataset.quest]);
    if (box.checked) done += 1;
  });
  $("#questCount").textContent = `${done}/3`;
}

function renderAdmin() {
  const students = db.users.filter((user) => user.role === "student");
  $("#studentCount").textContent = `${students.length} learners`;
  $("#courseCount").textContent = `${db.courses.length} courses`;
  $("#studentTable").innerHTML = students
    .map((student) => {
      const enrollments = db.enrollments.filter((item) => item.userId === student.id);
      const avg = enrollments.length ? Math.round(enrollments.reduce((sum, item) => sum + item.progress, 0) / enrollments.length) : 0;
      return `<tr><td>${student.name}</td><td>${student.role}</td><td>${enrollments.length}</td><td>${avg}%</td></tr>`;
    })
    .join("");

  $("#adminCourseList").innerHTML = db.courses
    .map((course) => {
      const enrollments = db.enrollments.filter((item) => item.courseId === course.id);
      return `
        <div class="admin-course-row">
          <div>
            <strong>${course.title}</strong>
            <p>${db.subjects[course.subject]?.title || course.subject} - ${course.level} - ${enrollments.length} enrollments</p>
            ${enrollments
              .map(
                (item) => `
                  <div class="progress-control">
                    <span>${db.users.find((user) => user.id === item.userId)?.name || item.userId}</span>
                    <input type="number" min="0" max="100" value="${item.progress}" data-admin-progress="${course.id}" data-user-id="${item.userId}" />
                    <span>%</span>
                  </div>
                `
              )
              .join("")}
          </div>
          <button class="ghost-outline" type="button" data-delete-course="${course.id}">Delete</button>
        </div>
      `;
    })
    .join("");
}

function renderAll() {
  updateHero();
  renderShell();
  renderCourses();
  renderStudentDashboard();
  renderAdmin();
}

async function refreshAfter(promise, successMessage) {
  try {
    await promise;
    renderAll();
    if (successMessage) showToast(successMessage);
  } catch (error) {
    showToast(error.message);
  }
}

async function enrollCourse(courseId) {
  const user = currentUser();
  if (!user) {
    openModal("#authModal");
    showToast("Sign in as a student before enrolling.");
    return;
  }
  if (user.role !== "student") {
    showToast("Admins can manage courses, but only students can enroll.");
    return;
  }
  await refreshAfter(
    api("/api/enroll", { method: "POST", body: JSON.stringify({ userId: user.id, courseId }) }),
    "Course enrolled and saved in MongoDB."
  );
}

function openCourse(courseId) {
  const course = db.courses.find((item) => item.id === courseId);
  if (!course) return;
  ui.activeCourseId = courseId;
  $("#learnCategory").textContent = course.category;
  $("#learnTitle").textContent = course.title;
  $("#learnSummary").textContent = course.summary;
  const enrollment = getEnrollment(courseId);
  const completed = enrollment?.completedLessons || 0;
  $("#lessonName").textContent = course.lessons[Math.min(completed, course.lessons.length - 1)] || "Module 1";
  $("#lessonList").innerHTML = course.lessons
    .map((lesson, index) => `<li class="${index < completed ? "is-complete" : ""}">${lesson}</li>`)
    .join("");
  $("#downloadCertificate").disabled = !enrollment || enrollment.progress < 100;
  openModal("#learnModal");
}

async function completeLesson() {
  const user = currentUser();
  if (!user || user.role !== "student") {
    openModal("#authModal");
    showToast("Sign in as a student to track progress.");
    return;
  }
  const enrollment = getEnrollment(ui.activeCourseId);
  if (!enrollment) {
    showToast("Enroll in a course first.");
    return;
  }
  await refreshAfter(
    api("/api/complete-lesson", { method: "POST", body: JSON.stringify({ userId: user.id, courseId: ui.activeCourseId }) }),
    "Lesson complete. MongoDB progress updated."
  );
  openCourse(ui.activeCourseId);
}

$$("[data-tab]").forEach((tab) => {
  tab.addEventListener("click", () => {
    ui.subject = tab.dataset.tab;
    ui.page = 1;
    $("#courseSearch").value = "";
    $$("[data-tab]").forEach((item) => item.classList.toggle("is-active", item === tab));
    renderAll();
  });
});

$$("[data-level]").forEach((button) => {
  button.addEventListener("click", () => {
    ui.level = button.dataset.level;
    ui.page = 1;
    $$("[data-level]").forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    renderAll();
  });
});

$$("[data-sort]").forEach((button) => {
  button.addEventListener("click", () => {
    ui.sort = button.dataset.sort;
    $$("[data-sort]").forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    renderAll();
  });
});

$$("[data-page]").forEach((button) => button.addEventListener("click", () => { ui.page = Number(button.dataset.page); renderAll(); }));
$("[data-page-prev]").addEventListener("click", () => { ui.page = Math.max(1, ui.page - 1); renderAll(); });
$("[data-page-next]").addEventListener("click", () => { ui.page += 1; renderAll(); });
$("#courseSearch").addEventListener("input", () => { ui.page = 1; renderAll(); });

document.addEventListener("click", async (event) => {
  if (event.target.closest("#authButton")) {
    openModal("#authModal");
  }
  if (event.target.closest("#logoutButton")) {
    await refreshAfter(api("/api/logout", { method: "POST" }), "Signed out.");
  }
  if (event.target.closest("[data-close-modal]") || event.target.classList.contains("modal-backdrop")) closeModals();
  const authMode = event.target.closest("[data-auth-mode]");
  if (authMode) setAuthMode(authMode.dataset.authMode);
  const enroll = event.target.closest("[data-enroll]");
  if (enroll) await enrollCourse(enroll.dataset.enroll);
  const open = event.target.closest("[data-open-course]");
  if (open) openCourse(open.dataset.openCourse);
  if (event.target.closest("[data-get-started]") || event.target.closest("[data-browse-all]")) $("#catalogue").scrollIntoView({ behavior: "smooth" });
  if (event.target.closest("[data-open-login]")) openModal("#authModal");
  if (event.target.closest("[data-calendar]")) showToast("Calendar placeholder. Events can be stored in MongoDB next.");
  if (event.target.closest("[data-path]")) $("#paths").scrollIntoView({ behavior: "smooth" });
  const del = event.target.closest("[data-delete-course]");
  if (del) await refreshAfter(api(`/api/courses/${del.dataset.deleteCourse}`, { method: "DELETE" }), "Course deleted from MongoDB.");
});

const resumeCourse = $("#resumeCourse");
if (resumeCourse) {
  resumeCourse.addEventListener("click", () => {
    if (ui.activeCourseId) openCourse(ui.activeCourseId);
    else showToast("Enroll in a course first.");
  });
}

const markLessonComplete = $("#markLessonComplete");
if (markLessonComplete) {
  markLessonComplete.addEventListener("click", completeLesson);
}

const completeLessonBtn = $("#completeLesson");
if (completeLessonBtn) {
  completeLessonBtn.addEventListener("click", completeLesson);
}

const downloadCertificate = $("#downloadCertificate");
if (downloadCertificate) {
  downloadCertificate.addEventListener("click", () => {
    const enrollment = getEnrollment(ui.activeCourseId);
    showToast(
      enrollment?.progress >= 100
        ? "Certificate generated from MongoDB progress."
        : "Complete the course to unlock the certificate."
    );
  });
}
$("#courseForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  await refreshAfter(
    api("/api/courses", {
      method: "POST",
      body: JSON.stringify(Object.fromEntries(form.entries())),
    }),
    "Course saved to MongoDB."
  );
  event.currentTarget.reset();
});
document.addEventListener("change", async (event) => {
  const input = event.target.closest("[data-admin-progress]");
  if (!input) return;
  await refreshAfter(
    api("/api/progress", {
      method: "PATCH",
      body: JSON.stringify({ userId: input.dataset.userId, courseId: input.dataset.adminProgress, progress: input.value }),
    }),
    "Progress updated in MongoDB."
  );
});
$("#seedDemoData").addEventListener("click", () => refreshAfter(api("/api/reset", { method: "POST" }), "MongoDB demo data restored."));
$("#loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("#loginError").textContent = "";

  const formElement = event.currentTarget;
  const form = new FormData(formElement);

  try {
    await api("/api/login", {
      method: "POST",
      body: JSON.stringify({
        id: form.get("id"),
        password: form.get("password")
      })
    });

    const user = currentUser(); // ✅ get logged in user

    formElement.reset();
    closeModals();
    renderAll();

    showToast(`Signed in as ${user?.name || "User"}.`);

    $("#dashboard").scrollIntoView({
      behavior: "smooth"
    });

  } catch (error) {
    $("#loginError").textContent = error.message;
  }
});
$("#signupForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("#signupError").textContent = "";

  const formElement = event.currentTarget;
  const form = new FormData(formElement);

  try {
    await api("/api/signup", {
      method: "POST",
      body: JSON.stringify({
        name: form.get("name").trim(),
        id: form.get("id").trim().toLowerCase(),
        email: form.get("email").trim().toLowerCase(),
        password: form.get("password").trim()
      })
    });

    formElement.reset();
    setAuthMode("login");
    closeModals();
    renderAll();

    showToast("Account created successfully. Please sign in.");
  } catch (error) {
    $("#signupError").textContent = error.message;
  }
});
$("#newsletterForm").addEventListener("submit", (event) => {
  event.preventDefault();
  showToast("Newsletter UI is ready. Add a MongoDB collection for subscribers next.");
  event.currentTarget.reset();
});

loadState();
setAuthMode("login");
