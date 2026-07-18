// ---------- LOGIN PAGE ----------
const loginForm = document.getElementById('login-form');

if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const email = document.getElementById('email-input').value;
        const password = document.getElementById('password-input').value;

        const res = await fetch('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const result = await res.json();

        if (res.ok) {
            window.location.href = '/dashboard';
        } else {
            alert(result.error);
        }
    });
}
// ---------- REGISTER PAGE ----------
const registerForm = document.getElementById('register-form');

if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const name = document.getElementById('name-input').value;
        const email = document.getElementById('email-input').value;
        const password = document.getElementById('password-input').value;

        const res = await fetch('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password })
        });

        const result = await res.json();

        if (res.ok) {
            window.location.href = '/';
        } else {
            alert(result.error);
        }
    });
}

// ---------- DASHBOARD PAGE ----------
const taskList = document.getElementById('task-list');

if (taskList) {
    loadTasks();
    loadProgress();

    document.getElementById('add-task-form').addEventListener('submit', async (e) => {
        e.preventDefault();

        const title = document.getElementById('title-input').value;
        const deadline = document.getElementById('deadline-input').value;

        await fetch('/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, deadline })
        });

        document.getElementById('title-input').value = '';
        document.getElementById('deadline-input').value = '';

        loadTasks();
        loadProgress();
    });
}

async function loadTasks() {
    const res = await fetch('/tasks');

    if (res.status === 401) {
        window.location.href = '/';
        return;
    }

    const tasks = await res.json();

    taskList.innerHTML = tasks.map(t => {
        const daysLeft = getDaysLeft(t.deadline);
        return `
            <li class="task">
                <span class="task-title">${t.title}</span>
                <span class="task-deadline">${t.deadline || 'no deadline'} (${daysLeft})</span>
                <input type="checkbox" ${t.done ? 'checked' : ''} onchange="toggleDone(${t.id}, this.checked)">
                <button onclick="deleteTask(${t.id})">✕</button>
            </li>
        `;
    }).join('');
}

async function loadProgress() {
    const res = await fetch('/progress');
    const data = await res.json();
    document.getElementById('progress-text').textContent =
        `Progress: ${data.progress}% (${data.done}/${data.total})`;
}

function getDaysLeft(deadline) {
    if (!deadline) return 'no date';
    const diff = Math.ceil((new Date(deadline) - new Date()) / (1000 * 60 * 60 * 24));
    if (diff < 0) return `${Math.abs(diff)}d overdue`;
    if (diff === 0) return 'due today';
    return `${diff}d left`;
}

async function toggleDone(id, done) {
    await fetch(`/tasks/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ done })
    });
    loadProgress();
}

async function deleteTask(id) {
    await fetch(`/tasks/${id}`, { method: 'DELETE' });
    loadTasks();
    loadProgress();
}