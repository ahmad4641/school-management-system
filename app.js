const API_ORIGIN = window.location.protocol === "file:" ? "http://eduschool.test:8080" : window.location.origin;
const API_BASE = `${API_ORIGIN}/api/v1`;
const TOKEN_KEY = "educore_token";
const USER_KEY = "educore_user";
const DEFAULT_EMAIL = "admin@educore.test";
const DEFAULT_PASSWORD = "admin123";
const DEFAULT_USER = {
  id: "usr_admin",
  name: "Admin User",
  email: DEFAULT_EMAIL,
  role: "admin",
  phone: "03000000001",
};
const FALLBACK_DASHBOARD = {
  stats: {
    students: 6,
    staff: 3,
    classes: 4,
    users: 6,
    attendanceRate: 95.2,
    feeCollected: 51500,
    feeDue: 30500,
    openAlerts: 2,
  },
  trend: [
    { label: "Thu", value: 100 },
    { label: "Fri", value: 83 },
    { label: "Sat", value: 100 },
    { label: "Sun", value: 100 },
    { label: "Mon", value: 100 },
    { label: "Tue", value: 67 },
    { label: "Wed", value: 100 },
  ],
  today: [
    { title: "Attendance Sync", copy: "4 classes active", status: "Complete" },
    { title: "Fee Receipts", copy: "Rs 51,500 collected", status: "Active" },
    { title: "Exam Setup", copy: "Mid Term schedule draft", status: "Review" },
    { title: "SMS Alerts", copy: "2 absence alerts queued", status: "Pending" },
  ],
};

const state = {
  page: "dashboard",
  setupTab: "branding",
  token: localStorage.getItem(TOKEN_KEY) || "",
  user: readStoredUser() || DEFAULT_USER,
  profile: null,
  dashboard: FALLBACK_DASHBOARD,
  records: {},
  meta: {},
  lookups: { users: {}, students: {}, classes: {}, subjects: {} },
  loading: false,
  booted: true,
  search: {},
  pageNo: {},
  modal: null,
  lookupsLoaded: false,
  offlineError: "",
};

const fallbackProfile = {
  name: "EduCore School",
  phone: "",
  email: "",
  address: "Lahore, Punjab, Pakistan",
  tagline: "Excellence in Education",
  current_session: "2026-2027",
};

const navItems = [
  { id: "dashboard", label: "Dashboard", icon: "dashboard" },
  { id: "settings", label: "Settings", icon: "settings" },
  { id: "students", label: "Students", icon: "students" },
  { id: "attendance", label: "Attendance", icon: "attendance" },
  { id: "fees", label: "Fee Management", icon: "fees" },
  { id: "academics", label: "Academics & Exams", icon: "academics" },
  { id: "timetable", label: "Timetable", icon: "timetable" },
  { id: "communication", label: "Communication", icon: "communication" },
  { id: "staff", label: "Staff & HR", icon: "staff" },
  { id: "library", label: "Library", icon: "library" },
  { id: "reports", label: "Reports", icon: "reports" },
  { id: "users", label: "User Roles", icon: "users" },
];

const setupTabs = [
  { id: "overview", label: "Overview", icon: "dashboard" },
  { id: "classes", label: "Classes", icon: "classes" },
  { id: "sections", label: "Sections", icon: "sections" },
  { id: "assign-sections", label: "Assign Sections", icon: "link" },
  { id: "subjects", label: "Subjects", icon: "book" },
  { id: "assign-subjects", label: "Assign Subjects", icon: "link" },
  { id: "add-exam", label: "Add Exam", icon: "exam" },
  { id: "assign-exams", label: "Assign Exams", icon: "link" },
  { id: "session", label: "Session", icon: "calendar" },
  { id: "branding", label: "Branding", icon: "branding" },
];

const pageMeta = {
  dashboard: ["Live Operations", "Admin Dashboard", "Real-time view for attendance, fees, academics, and school activity."],
  settings: ["Core Settings Workspace", "School Branding", "Manage logo, signatures, contact details, classes, sections, and live setup."],
  students: ["Student Records", "Student Management", "Registration, roll numbers, parent links, transfers, imports, and alumni records."],
  attendance: ["Daily Operations", "Attendance Management", "Class-wise attendance, absence alerts, teacher tracking, and monthly reports."],
  fees: ["Finance Desk", "Fee Management", "Fee structures, receipts, concessions, reminders, and defaulter reports."],
  academics: ["Academic Office", "Academics & Examinations", "Subjects, exams, marks, GPA, report cards, rankings, and progress tracking."],
  timetable: ["Planning", "Timetable Management", "Class schedules, teacher conflict detection, room allocation, and substitutions."],
  communication: ["Connect", "Communication Center", "Announcements, homework, parent messages, event alerts, SMS, and email."],
  staff: ["HR Office", "Staff & HR Management", "Staff profiles, salaries, attendance, leaves, documents, and evaluations."],
  library: ["Library", "Library Management", "Book catalog, issue and return records, fines, and borrowing history."],
  reports: ["Analytics", "Reports & Analytics", "Attendance trends, fee collection, academic performance, PDF and Excel exports."],
  users: ["Security", "User Roles & Access", "Admin, teacher, parent, student, accountant, and super admin permissions."],
};

const moduleConfig = {
  students: {
    endpoint: "/students",
    icon: "students",
    columns: [["roll_no", "Roll No"], ["name", "Student"], ["class_id", "Class"], ["parent_id", "Parent"], ["status", "Status"]],
    cards: [["Registration", "Student profile with guardian, class, contact, and documents."], ["Bulk Import", "Excel and CSV ready structure for large student data."], ["Transfers", "Move students across class, section, year, or alumni records."]],
    fields: [
      ["roll_no", "Roll No", "text"],
      ["name", "Student Name", "text"],
      ["class_id", "Class", "class"],
      ["parent_id", "Parent", "parent"],
      ["dob", "Date of Birth", "date"],
      ["phone", "Phone", "text"],
      ["address", "Address", "text"],
      ["status", "Status", "select", ["active", "transfer_review", "alumni"]],
    ],
  },
  attendance: {
    endpoint: "/attendance",
    icon: "attendance",
    columns: [["date", "Date"], ["student_id", "Student"], ["class_id", "Class"], ["status", "Status"], ["marked_by", "Marked By"]],
    cards: [["Class Marking", "Teachers mark present, absent, late, and leave."], ["Parent Alerts", "Absence records are ready for SMS/email workflows."], ["Reports", "Class and monthly attendance reporting APIs are included."]],
    fields: [
      ["student_id", "Student", "student"],
      ["class_id", "Class", "class"],
      ["date", "Date", "date"],
      ["status", "Status", "select", ["present", "absent", "late", "leave"]],
      ["marked_by", "Marked By", "teacher"],
    ],
  },
  fees: {
    endpoint: "/fees/payments",
    icon: "fees",
    columns: [["receipt_no", "Receipt"], ["student_id", "Student"], ["amount", "Amount"], ["date", "Date"], ["status", "Status"]],
    cards: [["Fee Structure", "Tuition, transport, lab, and custom templates."], ["Receipts", "Payment records with searchable receipts."], ["Defaulters", "Due and overdue reports are API-ready."]],
    fields: [
      ["student_id", "Student", "student"],
      ["amount", "Amount", "number"],
      ["date", "Date", "date"],
      ["status", "Status", "select", ["paid", "due", "overdue", "partial"]],
    ],
  },
  academics: {
    endpoint: "/exams",
    icon: "academics",
    columns: [["name", "Exam"], ["class_id", "Class"], ["start_date", "Start"], ["end_date", "End"], ["status", "Status"]],
    cards: [["Marks Entry", "Marks and grades are linked to students and subjects."], ["Report Cards", "PDF report-card structure is ready for production."], ["Curriculum", "Subjects, exams, homework, and timetable connect cleanly."]],
    fields: [
      ["name", "Exam Name", "text"],
      ["class_id", "Class", "class"],
      ["start_date", "Start Date", "date"],
      ["end_date", "End Date", "date"],
      ["status", "Status", "select", ["scheduled", "draft", "published"]],
    ],
  },
  timetable: {
    endpoint: "/timetable",
    icon: "timetable",
    columns: [["day", "Day"], ["class_id", "Class"], ["subject_id", "Subject"], ["time_slot", "Time"], ["room", "Room"]],
    cards: [["Builder", "Weekly schedule by class, subject, teacher, room, time."], ["Conflict Checks", "Backend shape supports teacher and room conflicts."], ["Print Views", "Data is ready for class-wise and teacher-wise timetables."]],
    fields: [
      ["class_id", "Class", "class"],
      ["subject_id", "Subject", "subject"],
      ["day", "Day", "select", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]],
      ["time_slot", "Time Slot", "text"],
      ["room", "Room", "text"],
      ["teacher_id", "Teacher", "teacher"],
    ],
  },
  communication: {
    endpoint: "/notices",
    icon: "communication",
    columns: [["title", "Title"], ["target_role", "Target"], ["body", "Message"], ["created_by", "Created By"], ["created_at", "Created"]],
    cards: [["Announcements", "School-wide, class, and role-based notices."], ["Parent Messages", "Message history supports portal and SMS channels."], ["Homework", "Homework module is connected in the API."]],
    fields: [
      ["title", "Title", "text"],
      ["body", "Message", "textarea"],
      ["target_role", "Target", "select", ["all", "parent", "student", "teacher", "admin"]],
      ["created_by", "Created By", "admin"],
    ],
  },
  staff: {
    endpoint: "/staff",
    icon: "staff",
    columns: [["name", "Name"], ["designation", "Designation"], ["salary", "Salary"], ["join_date", "Join Date"], ["status", "Status"]],
    cards: [["Profiles", "Staff documents, role, salary, join date."], ["Payroll", "Salary data is attached for finance reports."], ["Evaluation", "Status and attendance fields support HR tracking."]],
    fields: [
      ["user_id", "User Account", "user"],
      ["name", "Name", "text"],
      ["designation", "Designation", "text"],
      ["salary", "Salary", "number"],
      ["join_date", "Join Date", "date"],
      ["status", "Status", "select", ["active", "on_leave", "inactive"]],
    ],
  },
  library: {
    endpoint: "/library/books",
    icon: "library",
    columns: [["title", "Book"], ["author", "Author"], ["isbn", "ISBN"], ["available_qty", "Available"], ["created_at", "Created"]],
    cards: [["Catalog", "Title, author, ISBN, and stock records."], ["Issue Return", "Ready to attach borrowing history."], ["Fines", "Fine logic can build on due-date records."]],
    fields: [
      ["title", "Book Title", "text"],
      ["author", "Author", "text"],
      ["isbn", "ISBN", "text"],
      ["available_qty", "Available Qty", "number"],
    ],
  },
  reports: {
    endpoint: "/reports/attendance",
    icon: "reports",
    columns: [["class_name", "Class"], ["status", "Status"], ["total", "Total"]],
    cards: [["Attendance Analytics", "Class-wise status summary."], ["Finance Reports", "Fee collection summary endpoint is included."], ["Export Center", "CSV export works from the table toolbar."]],
    fields: [],
  },
  users: {
    endpoint: "/users",
    icon: "users",
    columns: [["name", "Name"], ["email", "Email"], ["role", "Role"], ["phone", "Phone"], ["created_at", "Created"]],
    cards: [["Super Admin", "Full system owner access."], ["School Admin", "Full school operations access."], ["Restricted Portals", "Teacher, parent, student, and accountant roles."]],
    fields: [
      ["name", "Name", "text"],
      ["email", "Email", "email"],
      ["password", "Password", "password"],
      ["role", "Role", "select", ["admin", "teacher", "parent", "student", "accountant", "super_admin"]],
      ["phone", "Phone", "text"],
    ],
  },
  classes: {
    endpoint: "/classes",
    icon: "classes",
    columns: [["name", "Class"], ["section", "Section"], ["year", "Year"], ["teacher_id", "Teacher"], ["capacity", "Capacity"]],
    fields: [["name", "Class Name", "text"], ["section", "Section", "text"], ["year", "Academic Year", "text"], ["teacher_id", "Teacher", "teacher"], ["capacity", "Capacity", "number"]],
  },
  subjects: {
    endpoint: "/subjects",
    icon: "book",
    columns: [["name", "Subject"], ["class_id", "Class"], ["teacher_id", "Teacher"], ["total_marks", "Marks"]],
    fields: [["name", "Subject Name", "text"], ["class_id", "Class", "class"], ["teacher_id", "Teacher", "teacher"], ["total_marks", "Total Marks", "number"]],
  },
};

const iconPaths = {
  dashboard: '<path d="M4 13h6V4H4v9Zm0 7h6v-5H4v5Zm10 0h6v-9h-6v9Zm0-16v5h6V4h-6Z"/>',
  settings: '<path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z"/><path d="M19.4 15a7.8 7.8 0 0 0 .1-1 7.8 7.8 0 0 0-.1-1l2-1.5-2-3.4-2.4 1a7 7 0 0 0-1.8-1L15 5.5h-6l-.3 2.6a7 7 0 0 0-1.8 1l-2.4-1-2 3.4 2 1.5a7.8 7.8 0 0 0-.1 1 7.8 7.8 0 0 0 .1 1l-2 1.5 2 3.4 2.4-1a7 7 0 0 0 1.8 1l.3 2.6h6l.3-2.6a7 7 0 0 0 1.8-1l2.4 1 2-3.4-2.1-1.5Z"/>',
  students: '<path d="M16 11a4 4 0 1 0-8 0 4 4 0 0 0 8 0Z"/><path d="M4 21a8 8 0 0 1 16 0"/><path d="M19 8v5m2.5-2.5h-5"/>',
  attendance: '<path d="M7 3v3m10-3v3"/><path d="M4 7h16v14H4V7Z"/><path d="m8 14 2.5 2.5L16 11"/>',
  fees: '<path d="M4 7h16v10H4V7Z"/><path d="M8 17v2h8v-2"/><path d="M8 11h.01M12 11h4"/>',
  academics: '<path d="M4 19.5V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2Z"/><path d="M8 7h7M8 11h7"/>',
  timetable: '<path d="M5 4h14v16H5V4Z"/><path d="M8 8h8M8 12h8M8 16h4"/>',
  communication: '<path d="M4 5h16v11H7l-3 3V5Z"/><path d="M8 9h8M8 13h5"/>',
  staff: '<path d="M12 12a4 4 0 1 0-4-4 4 4 0 0 0 4 4Z"/><path d="M4 21a8 8 0 0 1 16 0"/><path d="M17 4h4v4"/>',
  library: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21V5.5Z"/><path d="M8 7h8M8 11h8"/>',
  reports: '<path d="M4 19V5h16v14H4Z"/><path d="M8 16V9m4 7V6m4 10v-4"/>',
  users: '<path d="M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"/><path d="M15 11a3 3 0 1 0 0-6"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M15 14a6 6 0 0 1 6 6"/>',
  classes: '<path d="M4 5h16v14H4V5Z"/><path d="M8 9h8M8 13h5"/>',
  sections: '<path d="M5 5h6v6H5V5Zm8 0h6v6h-6V5ZM5 13h6v6H5v-6Zm8 0h6v6h-6v-6Z"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.1 0l1.4-1.4a5 5 0 0 0-7.1-7.1L10.6 5"/><path d="M14 11a5 5 0 0 0-7.1 0l-1.4 1.4a5 5 0 0 0 7.1 7.1l.8-.8"/>',
  book: '<path d="M4 19.5V5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2Z"/><path d="M8 7h6"/>',
  exam: '<path d="M6 3h9l3 3v15H6V3Z"/><path d="M14 3v4h4"/><path d="m9 14 2 2 4-5"/>',
  calendar: '<path d="M7 3v3m10-3v3"/><path d="M4 7h16v14H4V7Z"/><path d="M8 11h3v3H8v-3Z"/>',
  branding: '<path d="M12 3 4 7v6c0 5 3.4 8 8 9 4.6-1 8-4 8-9V7l-8-4Z"/><path d="M9 13h6M9 10h6"/>',
  bell: '<path d="M18 16v-5a6 6 0 0 0-12 0v5l-2 2h16l-2-2Z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  save: '<path d="M5 3h12l2 2v16H5V3Z"/><path d="M8 3v6h8V3"/><path d="M8 17h8"/>',
  guide: '<path d="M4 19.5V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2Z"/><path d="M8 7h7M8 11h5"/>',
  upload: '<path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M5 20h14"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
};

function icon(name) {
  const path = iconPaths[name] || iconPaths.dashboard;
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
}

async function api(path, options = {}) {
  let response;
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 6000);
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(state.token ? { Authorization: `Bearer ${state.token}` } : {}),
        ...(options.headers || {}),
      },
    });
  } catch (error) {
    throw new Error("Backend server connect nahi ho raha. OPEN_SCHOOL_DOMAIN.bat run karo aur black window open rakho.");
  } finally {
    window.clearTimeout(timeout);
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload?.success) {
    if (response.status === 401 || response.status === 403) {
      clearSession();
    }
    throw new Error(payload?.error || "API request failed");
  }
  return payload.data;
}

function collectionItems(data) {
  if (Array.isArray(data)) return data;
  return data?.items || [];
}

function collectionMeta(data) {
  return data?.meta || { page: 1, pages: 1, total: collectionItems(data).length, limit: 50, search: "" };
}

function readStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || "null");
  } catch {
    return null;
  }
}

function saveSession(data) {
  state.token = data.token;
  state.user = data.user;
  localStorage.setItem(TOKEN_KEY, data.token);
  localStorage.setItem(USER_KEY, JSON.stringify(data.user));
}

function clearSession() {
  state.token = "";
  state.user = null;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function login(email, password) {
  const data = await api("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  saveSession(data);
  state.offlineError = "";
  await refreshAll();
  showToast("Login successful.");
  render();
}

async function directLogin() {
  await login(DEFAULT_EMAIL, DEFAULT_PASSWORD);
}

async function ensureAuth() {
  if (state.token) return;
  await directLogin();
}

async function boot() {
  render();
  if (!state.token) {
    try {
      await directLogin();
    } catch (error) {
      state.offlineError = error.message;
      showToast(error.message);
      render();
    }
    render();
    return;
  }
  try {
    await refreshAll();
  } catch (error) {
    clearSession();
    try {
      await directLogin();
      return;
    } catch (retryError) {
      state.offlineError = retryError.message;
      showToast(retryError.message);
    }
  }
  render();
}

async function refreshAll() {
  await Promise.all([loadProfile(), loadLookups(), loadPageData()]);
}

async function loadProfile() {
  state.profile = await api("/school-profile");
}

async function loadLookups(force = false) {
  if (state.lookupsLoaded && !force) return;
  const [users, students, classes, subjects] = await Promise.all([
    api("/users?limit=250"),
    api("/students?limit=250"),
    api("/classes?limit=250"),
    api("/subjects?limit=250"),
  ]);
  const userItems = collectionItems(users);
  const studentItems = collectionItems(students);
  const classItems = collectionItems(classes);
  const subjectItems = collectionItems(subjects);
  state.lookups.users = Object.fromEntries(userItems.map((item) => [item.id, item]));
  state.lookups.students = Object.fromEntries(studentItems.map((item) => [item.id, item]));
  state.lookups.classes = Object.fromEntries(classItems.map((item) => [item.id, item]));
  state.lookups.subjects = Object.fromEntries(subjectItems.map((item) => [item.id, item]));
  state.lookupsLoaded = true;
}

async function loadCollection(key, endpoint, limit = 25) {
  const page = state.pageNo[key] || 1;
  const q = encodeURIComponent(state.search[key] || "");
  const data = await api(`${endpoint}?page=${page}&limit=${limit}&q=${q}`);
  state.records[key] = collectionItems(data);
  state.meta[key] = collectionMeta(data);
}

async function loadPageData() {
  state.loading = false;
  try {
    if (state.page === "dashboard") {
      state.dashboard = await api("/dashboard");
      return;
    }
    if (state.page === "settings") {
      await Promise.all([
        loadProfile(),
        loadLookups(),
        loadCollection("classes", "/classes", 50),
        loadCollection("subjects", "/subjects", 50),
        loadCollection("academics", "/exams", 50),
      ]);
      return;
    }
    const config = moduleConfig[state.page];
    if (config) {
      await loadCollection(state.page, config.endpoint, state.page === "reports" ? 100 : 25);
    }
  } catch (error) {
    showToast(error.message);
  } finally {
    state.loading = false;
  }
}

function activeProfile() {
  return state.profile || fallbackProfile;
}

function render() {
  const app = document.getElementById("app");
  if (state.offlineError) {
    app.innerHTML = renderOffline();
    return;
  }
  if (!state.user) {
    app.innerHTML = renderLogin();
    return;
  }
  const [kicker, title, subtitle] = pageMeta[state.page];
  app.innerHTML = `
    <div class="app-shell">
      ${renderSidebar()}
      <main class="main">
        <header class="topbar">
          <div>
            <div class="page-kicker">${kicker}</div>
            <h1 class="page-title">${title}</h1>
            <p class="page-subtitle">${subtitle}</p>
          </div>
          <div class="top-actions">
            <button class="button success" data-action="fill-demo">${icon("plus")} Fill Dummy Data</button>
            <button class="button primary" data-action="open-create" data-create-key="users">Admin Register</button>
            <button class="button" data-action="guide">${icon("guide")} User Guide</button>
            <button class="icon-button" title="Notifications" data-action="notify">${icon("bell")}</button>
            <div class="avatar avatar-button" title="Admin user">
              <span class="avatar-badge">${initials(state.user.name)}</span>
              <span class="avatar-text"><strong>${escapeHtml(state.user.name)}</strong><span>${escapeHtml(state.user.role)}</span></span>
            </div>
          </div>
        </header>
        <section class="content">
          ${state.loading ? renderLoading() : renderPage()}
        </section>
      </main>
      ${state.modal ? renderModal() : ""}
    </div>
  `;
}

function renderOffline() {
  return `
    <main class="login-screen">
      <section class="login-panel">
        <div class="login-brand">
          <span class="brand-mark">EC</span>
          <div>
            <h1>EduCore SMS</h1>
            <p>Backend connection required</p>
          </div>
        </div>
        <div class="system-strip">
          <span class="status-pill offline"></span>
          <strong>Server Offline</strong>
          <span>${escapeHtml(state.offlineError)}</span>
        </div>
        <div class="offline-steps">
          <strong>Fix:</strong>
          <span>1. OPEN_SCHOOL_DOMAIN.bat double-click karo.</span>
          <span>2. Black window close mat karo.</span>
          <span>3. Browser OPEN_SCHOOL_DOMAIN.bat se automatic open hoga.</span>
        </div>
        <button class="button primary" data-action="retry-connection">Retry Connection</button>
      </section>
    </main>
  `;
}

function renderLogin() {
  return `
    <main class="login-screen">
      <section class="login-panel">
        <div class="login-brand">
          <span class="brand-mark">EC</span>
          <div>
            <h1>EduCore SMS</h1>
            <p>Smart School Management System</p>
          </div>
        </div>
        <form class="login-form" data-form="login">
          <label class="field">
            <span class="label">Email</span>
            <input class="input" id="login-email" value="admin@educore.test" autocomplete="username" />
          </label>
          <label class="field">
            <span class="label">Password</span>
            <input class="input" id="login-password" type="password" value="admin123" autocomplete="current-password" />
          </label>
          <button class="button primary login-submit" type="submit">Login</button>
          <button class="button" type="button" data-action="demo-login">Use Demo Login</button>
        </form>
        <div class="login-foot">
          <span>Local API</span>
          <strong>${escapeHtml(API_BASE)}</strong>
        </div>
      </section>
    </main>
  `;
}

function renderSidebar() {
  const profile = activeProfile();
  return `
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">EC</div>
        <div class="brand-name">
          <div class="brand-title">${escapeHtml(profile.name)}</div>
          <div class="brand-subtitle">EduCore SMS</div>
        </div>
        <button class="mobile-menu" title="Menu" data-action="toggle-menu">${icon("menu")}</button>
      </div>
      <nav class="nav-list" aria-label="Main navigation">
      ${navItems.map((item) => `
          <button class="nav-button ${state.page === item.id ? "active" : ""}" data-page="${item.id}">
            <span class="nav-icon">${icon(item.icon)}</span>
            <span class="nav-label">${item.label}</span>
            <span class="nav-count">${navCount(item.id)}</span>
          </button>
        `).join("")}
      </nav>
    </aside>
  `;
}

function navCount(page) {
  if (page === "students") return state.dashboard?.stats?.students || "";
  if (page === "staff") return state.dashboard?.stats?.staff || "";
  if (page === "users") return state.dashboard?.stats?.users || "";
  if (page === "fees") return state.dashboard?.stats?.feeDue ? "Due" : "";
  return "";
}

function renderPage() {
  if (state.page === "dashboard") return renderDashboard();
  if (state.page === "settings") return renderSettings();
  return renderModulePage(state.page);
}

function renderLoading() {
  return `<section class="panel pad"><h2 class="panel-title">Loading EduCore SMS...</h2><p class="panel-note">Connecting with local API and SQLite database.</p></section>`;
}

function renderDashboard() {
  const dash = state.dashboard || { stats: {}, trend: [], today: [] };
  return `
    <section class="system-strip">
      <span class="status-pill online"></span>
      <strong>Backend Online</strong>
      <span>SQLite, REST API, auth token, audit logs, search and pagination are active.</span>
    </section>
    <section class="metric-grid">
      ${metric("Students", number(dash.stats.students), "Live records", "students", "blue")}
      ${metric("Attendance", `${dash.stats.attendanceRate || 0}%`, "Present + late rate", "attendance", "green")}
      ${metric("Fee Due", money(dash.stats.feeDue || 0), `${money(dash.stats.feeCollected || 0)} collected`, "fees", "amber")}
      ${metric("Open Alerts", number(dash.stats.openAlerts || 0), "Absence alerts", "bell", "red")}
    </section>
    <section class="two-column">
      <div class="panel">
        <div class="panel-head"><div><h2 class="panel-title">Weekly Attendance Trend</h2><p class="panel-note">Calculated from attendance API.</p></div><span class="badge green">Live API</span></div>
        <div class="chart">${(dash.trend || []).map((item, index) => bar(item.label, item.value, ["blue", "green", "amber"][index % 3])).join("")}</div>
      </div>
      <div class="panel pad">
        <h2 class="panel-title">Today</h2>
        <div class="status-list">${(dash.today || []).map((item, index) => status(String(item.title || "A").charAt(0), item.title, item.copy, ["green", "blue", "amber", "red"][index % 4], item.status)).join("")}</div>
      </div>
    </section>
    <section class="module-grid">
      ${setupCard("Secure Auth", "PBKDF2 password hashes, expiring tokens, logout, and protected write routes.")}
      ${setupCard("Data APIs", "Search, pagination, validation, soft delete, reports, and audit logging.")}
      ${setupCard("Frontend UX", "Login, searchable tables, modal create forms, API status, and CSV export.")}
    </section>
  `;
}

function renderSettings() {
  const active = setupTabs.find((tab) => tab.id === state.setupTab) || setupTabs[0];
  return `
    <section class="setup-workspace">
      <div class="workspace-head">
        <div>
          <div class="workspace-label">Core Settings Workspace</div>
          <h2 class="workspace-title">${active.label}</h2>
          <p class="workspace-copy">School identity, academic structure, exam setup, and operational defaults for the live school.</p>
        </div>
        <button class="button dark" data-action="checklist">Setup Checklist</button>
      </div>
      <div class="tabs" role="tablist">
        ${setupTabs.map((tab) => `
          <button class="tab ${state.setupTab === tab.id ? "active" : ""}" data-tab="${tab.id}" role="tab">
            <span class="tab-icon">${icon(tab.icon)}</span>${tab.label}
          </button>
        `).join("")}
      </div>
    </section>
    ${renderSetupTab()}
  `;
}

function renderSetupTab() {
  if (state.setupTab === "branding") return renderBranding();
  if (state.setupTab === "overview") return renderSetupOverview();
  if (state.setupTab === "classes") return renderDataPanel("classes", "Classes", "Academic classes and sections.", "classes");
  if (state.setupTab === "subjects") return renderDataPanel("subjects", "Subjects", "Curriculum and teacher assignments.", "subjects");
  if (state.setupTab === "add-exam") return renderExamForm();
  if (state.setupTab === "assign-exams") return renderDataPanel("academics", "Assign Exams", "Exam schedules mapped to classes.", "academics");
  if (state.setupTab === "session") return renderSession();
  if (state.setupTab === "assign-sections") return renderAssignSections();
  if (state.setupTab === "assign-subjects") return renderAssignSubjects();
  if (state.setupTab === "sections") return renderSections();
  return renderSetupOverview();
}

function renderBranding() {
  const profile = activeProfile();
  return `
    <section class="panel">
      <div class="panel-head">
        <div><h2 class="panel-title">School Branding</h2><p class="panel-note">Appears in sidebar branding, ID cards, report cards, receipts, and portals.</p></div>
        <div class="split-actions"><button class="button" data-action="preview-branding">Preview</button><button class="button primary" data-action="save-branding">${icon("save")} Save</button></div>
      </div>
      <div class="panel pad">
        <div class="form-grid">
          ${field("School Name", "profile-name", profile.name)}
          ${field("School Phone", "profile-phone", profile.phone)}
          ${field("School Email", "profile-email", profile.email)}
          ${field("School Address", "profile-address", profile.address)}
          ${field("School Tagline", "profile-tagline", profile.tagline, true)}
          ${field("Academic Session", "profile-session", profile.current_session)}
          <div class="field full"><span class="label">School Logo & Digital Signature</span><div class="upload-row"><button class="upload-box" data-action="upload-logo">${icon("upload")} Choose school logo</button><button class="upload-box" data-action="upload-signature">${icon("upload")} Choose principal signature</button></div></div>
        </div>
        <div class="form-actions"><button class="button" data-action="reset-form">Reset</button><button class="button primary" data-action="save-branding">${icon("save")} Save Branding</button></div>
      </div>
    </section>
  `;
}

function renderSetupOverview() {
  const dash = state.dashboard?.stats || {};
  return `
    <section class="quick-strip">
      ${quickStat(number(dash.students || Object.keys(state.lookups.students).length), "Students", "blue")}
      ${quickStat(number(dash.staff || 0), "Staff", "green")}
      ${quickStat(number(dash.classes || Object.keys(state.lookups.classes).length), "Classes", "amber")}
      ${quickStat(number(dash.users || Object.keys(state.lookups.users).length), "Roles", "red")}
    </section>
    <section class="module-grid">
      ${setupCard("Authentication", "Login screen, token expiry, role-aware write routes, and stronger hashes.")}
      ${setupCard("Database", "Students, users, classes, attendance, marks, fees, timetable, notices, staff, library, audit logs.")}
      ${setupCard("API Quality", "Validation, pagination, search, reports, soft delete fields, and consistent responses.")}
    </section>
  `;
}

function renderSections() {
  return `
    <section class="panel pad">
      <div class="panel-head" style="padding-left:0;padding-right:0;padding-top:0"><div><h2 class="panel-title">Sections</h2><p class="panel-note">Reusable sections and streams for all classes.</p></div><button class="button primary" data-action="open-create" data-create-key="classes">${icon("plus")} Add Class Section</button></div>
      <div class="chip-row"><span class="chip">Section A</span><span class="chip">Section B</span><span class="chip">Section C</span><span class="chip blue">Science</span><span class="chip blue">Arts</span><span class="chip blue">Computer Science</span><span class="chip red">Morning Shift</span><span class="chip red">Afternoon Shift</span></div>
    </section>
  `;
}

function renderAssignSections() {
  const classes = Object.values(state.lookups.classes);
  return `
    <section class="class-grid">
      ${classes.map((item) => `<article class="class-card"><div class="class-top"><span class="class-title">${escapeHtml(item.name)}</span><span class="badge blue">${escapeHtml(item.section)}</span></div><div class="chip-row"><span class="chip">${escapeHtml(item.year)}</span><span class="chip blue">${item.capacity} seats</span></div></article>`).join("")}
    </section>
  `;
}

function renderAssignSubjects() {
  return `
    <section class="module-grid">
      ${setupCard("Teacher Load", "Teacher assignment data supports conflict checks.")}
      ${setupCard("Curriculum Links", "Subjects feed exams, homework, marks, timetable, and report cards.")}
      ${setupCard("Progress Records", "Academic history stays attached to every student.")}
    </section>
    ${renderDataPanel("subjects", "Subject Assignments", "Live subjects from the SQLite API.", "subjects")}
  `;
}

function renderExamForm() {
  return `
    <section class="panel pad">
      <div class="form-grid">
        ${field("Exam Name", "exam-name", "Mid Term 2026")}
        ${field("Start Date", "exam-start", "2026-08-10")}
        ${field("End Date", "exam-end", "2026-08-22")}
        <label class="field"><span class="label">Class</span><select class="select" id="exam-class">${selectOptions("class")}</select></label>
      </div>
      <div class="form-actions"><button class="button primary" data-action="save-exam">${icon("save")} Save Exam</button></div>
    </section>
  `;
}

function renderSession() {
  const profile = activeProfile();
  return `<section class="panel pad"><div class="form-grid">${field("Academic Session", "profile-session-only", profile.current_session)}${field("Session Start", "session-start", "2026-04-01")}${field("Session End", "session-end", "2027-03-31")}</div><div class="form-actions"><button class="button primary" data-action="save-session">${icon("save")} Save Session</button></div></section>`;
}

function renderModulePage(page) {
  const config = moduleConfig[page];
  const records = state.records[page] || [];
  return `
    <section class="quick-strip">
      ${quickStat(number(state.meta[page]?.total ?? records.length), "Total Records", "blue")}
      ${quickStat(page === "fees" ? money(sum(records, "amount")) : number(Object.keys(state.lookups.classes).length), page === "fees" ? "Visible Amount" : "Classes", "green")}
      ${quickStat(page === "attendance" ? `${state.dashboard?.stats?.attendanceRate || 0}%` : "Search", page === "attendance" ? "Attendance" : "Enabled", "amber")}
      ${quickStat("CSV", "Export Ready", "red")}
    </section>
    <section class="module-grid">${config.cards.map(([title, copy]) => setupCard(title, copy)).join("")}</section>
    ${renderDataPanel(page, "Recent Records", "Live records from the local EduCore SMS API.", page)}
  `;
}

function renderDataPanel(recordKey, title, note, configKey) {
  const config = moduleConfig[configKey];
  const records = state.records[recordKey] || [];
  const meta = state.meta[recordKey] || { page: 1, pages: 1, total: records.length };
  const canCreate = configKey !== "reports";
  return `
    <section class="panel">
      <div class="panel-head data-head">
        <div><h2 class="panel-title">${title}</h2><p class="panel-note">${note}</p></div>
        <div class="table-tools">
          <input class="input table-search" data-search-key="${recordKey}" placeholder="Search records" value="${escapeHtml(state.search[recordKey] || "")}" />
          <button class="button" data-action="export-csv" data-export-key="${recordKey}">Export CSV</button>
          ${canCreate ? `<button class="button primary" data-action="open-create" data-create-key="${configKey}">${icon("plus")} New</button>` : ""}
        </div>
      </div>
      ${table([config.columns.map(([, label]) => label), ...records.map((record) => config.columns.map(([key]) => formatValue(key, record[key])))])}
      <div class="table-footer">
        <span>Showing ${records.length} of ${meta.total || records.length} records</span>
        <div class="split-actions">
          <button class="button" data-action="prev-page" data-page-key="${recordKey}" ${meta.page <= 1 ? "disabled" : ""}>Previous</button>
          <span class="page-count">Page ${meta.page || 1} / ${meta.pages || 1}</span>
          <button class="button" data-action="next-page" data-page-key="${recordKey}" ${meta.page >= meta.pages ? "disabled" : ""}>Next</button>
        </div>
      </div>
    </section>
  `;
}

function renderModal() {
  const key = state.modal.key;
  const config = moduleConfig[key];
  return `
    <div class="modal-backdrop" data-action="close-modal">
      <section class="modal" role="dialog" aria-modal="true" aria-label="Create ${key}" onclick="event.stopPropagation()">
        <div class="modal-head">
          <div><h2 class="panel-title">Add ${titleCase(key)}</h2><p class="panel-note">Validated by backend before saving.</p></div>
          <button class="icon-button" data-action="close-modal" title="Close">x</button>
        </div>
        <form data-form="create-record" data-create-key="${key}">
          <div class="form-grid">${config.fields.map(([name, label, type, options]) => modalField(name, label, type, options)).join("")}</div>
          <div class="form-actions"><button class="button" type="button" data-action="close-modal">Cancel</button><button class="button primary" type="submit">${icon("save")} Save Record</button></div>
        </form>
      </section>
    </div>
  `;
}

function modalField(name, label, type, options = []) {
  if (type === "textarea") return `<label class="field full"><span class="label">${label}</span><textarea class="textarea" name="${name}"></textarea></label>`;
  if (type === "select") return `<label class="field"><span class="label">${label}</span><select class="select" name="${name}">${options.map((value) => `<option value="${value}">${titleCase(value)}</option>`).join("")}</select></label>`;
  if (["class", "student", "subject", "teacher", "parent", "admin", "user"].includes(type)) return `<label class="field"><span class="label">${label}</span><select class="select" name="${name}">${selectOptions(type)}</select></label>`;
  const defaultValue = type === "date" ? new Date().toISOString().slice(0, 10) : "";
  return `<label class="field"><span class="label">${label}</span><input class="input" type="${type}" name="${name}" value="${defaultValue}" /></label>`;
}

function selectOptions(type) {
  if (type === "class") return Object.values(state.lookups.classes).map((item) => `<option value="${item.id}">${escapeHtml(className(item.id))}</option>`).join("");
  if (type === "student") return Object.values(state.lookups.students).map((item) => `<option value="${item.id}">${escapeHtml(item.name)}</option>`).join("");
  if (type === "subject") return Object.values(state.lookups.subjects).map((item) => `<option value="${item.id}">${escapeHtml(item.name)}</option>`).join("");
  const users = Object.values(state.lookups.users);
  const filtered = users.filter((user) => {
    if (type === "teacher") return user.role === "teacher";
    if (type === "parent") return user.role === "parent";
    if (type === "admin") return ["admin", "super_admin"].includes(user.role);
    return true;
  });
  return filtered.map((item) => `<option value="${item.id}">${escapeHtml(item.name)} (${escapeHtml(item.role)})</option>`).join("");
}

function field(label, id, value, full = false) {
  return `<label class="field ${full ? "full" : ""}"><span class="label">${label}</span><input class="input" id="${id}" value="${escapeHtml(value || "")}" /></label>`;
}

function table(rows) {
  if (!rows.length || rows.length === 1) return `<div class="empty-state"><strong>No records found</strong><span>Try another search or add a new record.</span></div>`;
  const [head, ...body] = rows;
  return `<div class="table-wrap"><table><thead><tr>${head.map((cell) => `<th>${cell}</th>`).join("")}</tr></thead><tbody>${body.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

function setupCard(title, copy) {
  return `<article class="module-card"><div class="module-head"><h3 class="module-title">${title}</h3><span class="badge">Ready</span></div><p class="module-copy">${copy}</p></article>`;
}

function quickStat(value, label, color) {
  return `<article class="quick-item"><span class="inline-icon" style="background: var(--${color});">${icon("reports")}</span><span><strong>${value}</strong><span>${label}</span></span></article>`;
}

function metric(label, value, trend, iconName, color) {
  return `<article class="metric-card"><div><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-trend">${trend}</div></div><div class="metric-icon ${color}">${icon(iconName)}</div></article>`;
}

function status(letter, title, copy, color, tag) {
  return `<div class="status-row"><span class="status-dot" style="background: var(--${color});">${letter}</span><span><span class="status-title">${escapeHtml(title)}</span><span class="status-copy">${escapeHtml(copy)}</span></span><span class="badge ${color === "red" ? "red" : color === "amber" ? "amber" : "blue"}">${escapeHtml(tag)}</span></div>`;
}

function bar(label, height, color) {
  return `<div class="bar-group"><div class="bar ${color}" style="height:${Math.max(12, Number(height) || 0)}%"></div><span>${escapeHtml(label)}</span></div>`;
}

function badge(text, color = "") {
  return `<span class="badge ${color}">${escapeHtml(String(text || "active").replaceAll("_", " "))}</span>`;
}

function formatValue(key, value) {
  if (value === null || value === undefined || value === "") return "-";
  if (key === "class_id") return escapeHtml(className(value));
  if (key === "student_id") return escapeHtml(state.lookups.students[value]?.name || value);
  if (["teacher_id", "marked_by", "created_by", "user_id", "parent_id"].includes(key)) return escapeHtml(state.lookups.users[value]?.name || value);
  if (key === "subject_id") return escapeHtml(state.lookups.subjects[value]?.name || value);
  if (["status", "role", "target_role"].includes(key)) {
    const raw = String(value);
    const color = raw.includes("overdue") || raw.includes("absent") ? "red" : raw.includes("due") || raw.includes("draft") || raw.includes("partial") ? "amber" : "blue";
    return badge(raw, color);
  }
  if (["amount", "salary"].includes(key)) return money(value);
  if (String(key).includes("date") || String(key).includes("_at")) return String(value).slice(0, 10);
  return escapeHtml(String(value));
}

function className(id) {
  const item = state.lookups.classes[id];
  return item ? `${item.name} ${item.section}` : id;
}

function initials(name) {
  return String(name || "Admin User").split(" ").map((part) => part[0]).join("").slice(0, 2).toUpperCase();
}

function number(value) {
  return Number(value || 0).toLocaleString();
}

function money(value) {
  return `Rs ${Number(value || 0).toLocaleString()}`;
}

function sum(records, key) {
  return records.reduce((total, item) => total + Number(item[key] || 0), 0);
}

function titleCase(value) {
  return String(value).replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function escapeHtml(value) {
  return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}

function valueOf(id) {
  const input = document.getElementById(id);
  return input ? input.value.trim() : "";
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("show"), 2600);
}

async function switchPage(page) {
  state.page = page;
  document.body.classList.remove("sidebar-open");
  await loadPageData();
  render();
}

async function saveBranding() {
  await ensureAuth();
  const payload = {
    name: valueOf("profile-name"),
    phone: valueOf("profile-phone"),
    email: valueOf("profile-email"),
    address: valueOf("profile-address"),
    tagline: valueOf("profile-tagline"),
    current_session: valueOf("profile-session") || valueOf("profile-session-only"),
  };
  state.profile = await api("/school-profile", { method: "PUT", body: JSON.stringify(payload) });
  showToast("School branding saved.");
  render();
}

async function saveExamFromSettings() {
  await ensureAuth();
  await api("/exams", {
    method: "POST",
    body: JSON.stringify({
      name: valueOf("exam-name") || "New Exam",
      class_id: valueOf("exam-class") || Object.keys(state.lookups.classes)[0],
      start_date: valueOf("exam-start") || new Date().toISOString().slice(0, 10),
      end_date: valueOf("exam-end") || new Date().toISOString().slice(0, 10),
      status: "scheduled",
    }),
  });
  await loadCollection("academics", "/exams", 50);
  showToast("Exam saved.");
  render();
}

async function createRecord(form) {
  await ensureAuth();
  const key = form.dataset.createKey;
  const config = moduleConfig[key];
  const payload = {};
  const formData = new FormData(form);
  for (const [name, value] of formData.entries()) {
    if (value !== "") payload[name] = value;
  }
  await api(config.endpoint, { method: "POST", body: JSON.stringify(payload) });
  state.modal = null;
  await Promise.all([loadLookups(true), loadPageData()]);
  showToast("Record saved.");
  render();
}

function exportCsv(key) {
  const configKey = key === "academics" ? "academics" : key;
  const config = moduleConfig[configKey];
  const records = state.records[key] || [];
  const headers = config.columns.map(([, label]) => label);
  const lines = [headers.join(",")];
  records.forEach((record) => {
    lines.push(config.columns.map(([fieldName]) => `"${String(formatPlain(fieldName, record[fieldName])).replaceAll('"', '""')}"`).join(","));
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${key}-records.csv`;
  link.click();
  URL.revokeObjectURL(url);
}

function formatPlain(key, value) {
  if (key === "class_id") return className(value);
  if (key === "student_id") return state.lookups.students[value]?.name || value || "";
  if (["teacher_id", "marked_by", "created_by", "user_id", "parent_id"].includes(key)) return state.lookups.users[value]?.name || value || "";
  if (key === "subject_id") return state.lookups.subjects[value]?.name || value || "";
  return value ?? "";
}

document.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    if (form.dataset.form === "login") {
      await login(valueOf("login-email"), valueOf("login-password"));
      return;
    }
    if (form.dataset.form === "create-record") {
      await createRecord(form);
    }
  } catch (error) {
    showToast(error.message);
  }
});

document.addEventListener("input", (event) => {
  const input = event.target.closest("[data-search-key]");
  if (!input) return;
  const key = input.dataset.searchKey;
  state.search[key] = input.value;
  state.pageNo[key] = 1;
  window.clearTimeout(document.searchTimer);
  document.searchTimer = window.setTimeout(async () => {
    const configKey = key === "classes" || key === "subjects" ? key : state.page;
    const config = moduleConfig[configKey] || moduleConfig[key];
    await loadCollection(key, config.endpoint, 25);
    render();
  }, 300);
});

document.addEventListener("click", async (event) => {
  const pageButton = event.target.closest("[data-page]");
  const tabButton = event.target.closest("[data-tab]");
  const actionButton = event.target.closest("[data-action]");

  try {
    if (pageButton) {
      await switchPage(pageButton.dataset.page);
      return;
    }
    if (tabButton) {
      state.setupTab = tabButton.dataset.tab;
      render();
      return;
    }
    if (!actionButton) return;

    const action = actionButton.dataset.action;
    if (action === "demo-login") {
      await directLogin();
      return;
    }
    if (action === "retry-connection") {
      state.offlineError = "";
      await directLogin();
      return;
    }
    if (action === "toggle-menu") {
      document.body.classList.toggle("sidebar-open");
      return;
    }
    if (action === "fill-demo") {
      await api("/seed", { method: "POST", body: JSON.stringify({}) });
      state.dashboard = null;
      state.records = {};
      state.meta = {};
      state.lookupsLoaded = false;
      await refreshAll();
      showToast("Dummy data restored.");
      render();
      return;
    }
    if (action === "save-branding" || action === "save-session") {
      await saveBranding();
      return;
    }
    if (action === "save-exam") {
      await saveExamFromSettings();
      return;
    }
    if (action === "open-create") {
      state.modal = { key: actionButton.dataset.createKey };
      render();
      return;
    }
    if (action === "close-modal") {
      state.modal = null;
      render();
      return;
    }
    if (action === "export-csv") {
      exportCsv(actionButton.dataset.exportKey);
      return;
    }
    if (action === "prev-page" || action === "next-page") {
      const key = actionButton.dataset.pageKey;
      const meta = state.meta[key] || { page: 1, pages: 1 };
      state.pageNo[key] = action === "prev-page" ? Math.max(1, meta.page - 1) : Math.min(meta.pages, meta.page + 1);
      const config = moduleConfig[key] || moduleConfig[state.page];
      await loadCollection(key, config.endpoint, 25);
      render();
      return;
    }

    const messages = {
      guide: `Demo login: admin@educore.test / admin123. API base: ${API_BASE}.`,
      notify: "No critical notifications right now.",
      checklist: "Setup checklist is connected to live profile, APIs, and SQLite data.",
      "preview-branding": "Branding preview refreshed.",
      "upload-logo": "File uploads are planned for the Cloudinary/S3 production phase.",
      "upload-signature": "Signature uploads are planned for the storage phase.",
      "reset-form": "Use Fill Dummy Data to restore original profile values.",
    };
    showToast(messages[action] || "Action complete.");
  } catch (error) {
    showToast(error.message);
  }
});

boot();
