
// GET HTML ELEMENTS

const taskTitle = document.getElementById("taskTitle");
const taskDescription = document.getElementById("taskDescription");
const taskDate = document.getElementById("taskDate");
const taskPriority = document.getElementById("taskPriority");
const addTaskBtn = document.getElementById("addTaskBtn");
const tasksContainer = document.getElementById("tasks");

const searchTask = document.getElementById("searchTask");
const dateSearch = document.getElementById("dateSearch");
const statusFilter = document.getElementById("statusFilter");
const priorityFilter = document.getElementById("priorityFilter");
const sortTasksSelect = document.getElementById("sortTasks");

let allTasks = [];


// GET LOCAL DATE

function getLocalDate() {
    const today = new Date();

    return [
        today.getFullYear(),
        String(today.getMonth() + 1).padStart(2, "0"),
        String(today.getDate()).padStart(2, "0")
    ].join("-");
}


// NORMALIZE DATE

function normalizeDate(date) {
    if (!date) return "";

    if (typeof date === "string") {
        return date.slice(0, 10);
    }

    return "";
}


// CHECK LOGIN SESSION

async function checkSession() {
    try {
        const response = await fetch("/check-session");

        if (!response.ok) {
            window.location.href = "/login.html";
            return false;
        }

        const user = await response.json();

        const heading = document.querySelector(".header-left h1");
        const profile = document.querySelector(".profile");

        if (heading) {
            heading.textContent = `Good to see you ${user.user_name}.`;
        }

        if (profile) {
            profile.textContent = user.user_name.charAt(0).toUpperCase();
        }

        return true;

    } catch (error) {
        console.error(error);
        alert("Unable to connect to server.");
        return false;
    }
}


// CHECK EXPIRED TASK

function isExpired(task) {
    if (!task.due_date || task.status === "Completed") {
        return false;
    }

    return task.status === "Expired" ||
        normalizeDate(task.due_date) < getLocalDate();
}


// GET ACTUAL TASK STATUS

function getTaskStatus(task) {
    if (isExpired(task)) {
        return "Expired";
    }

    return task.status;
}


// SORT TASKS

function sortTaskList(tasks) {
    const sortType = sortTasksSelect.value;

    const priorityOrder = {
        High: 1,
        Medium: 2,
        Low: 3
    };

    return [...tasks].sort((a, b) => {

        if (sortType === "earliest") {
            return normalizeDate(a.due_date).localeCompare(
                normalizeDate(b.due_date)
            );
        }

        if (sortType === "latest") {
            return normalizeDate(b.due_date).localeCompare(
                normalizeDate(a.due_date)
            );
        }

        const priorityDifference =
            (priorityOrder[a.priority] || 4) -
            (priorityOrder[b.priority] || 4);

        if (priorityDifference !== 0) {
            return priorityDifference;
        }

        return normalizeDate(a.due_date).localeCompare(
            normalizeDate(b.due_date)
        );
    });
}


// SEARCH AND FILTER TASKS

function filterTasks() {

    const searchValue = searchTask.value.toLowerCase().trim();
    const selectedDate = dateSearch.value;
    const selectedStatus = statusFilter.value;
    const selectedPriority = priorityFilter.value;

    const filteredTasks = allTasks.filter(task => {

        // SEARCH BY TITLE AND DESCRIPTION

        const matchesSearch =
            String(task.title || "").toLowerCase().includes(searchValue) ||
            String(task.description || "").toLowerCase().includes(searchValue);

        // SEARCH BY SELECTED CALENDAR DATE

        const matchesDate =
            selectedDate === "" ||
            normalizeDate(task.due_date) === selectedDate;

        // FILTER BY STATUS

        const matchesStatus =
            selectedStatus === "All" ||
            getTaskStatus(task) === selectedStatus;

        // FILTER BY PRIORITY

        const matchesPriority =
            selectedPriority === "All" ||
            task.priority === selectedPriority;

        return matchesSearch &&
            matchesDate &&
            matchesStatus &&
            matchesPriority;
    });

    return sortTaskList(filteredTasks);
}


// LOAD TASKS FROM DATABASE

async function loadTasks() {
    try {
        const response = await fetch("/tasks");

        if (response.status === 401) {
            window.location.href = "/login.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load tasks");
        }

        allTasks = await response.json();

        displayTasks();

    } catch (error) {
        console.error(error);
        tasksContainer.textContent = "Unable to load tasks.";
    }
}


// DISPLAY TASKS

function displayTasks() {

    tasksContainer.replaceChildren();

    updateStats();

    if (allTasks.length === 0) {
        const message = document.createElement("p");
        message.textContent = "No tasks added yet.";
        tasksContainer.appendChild(message);
        return;
    }

    const filteredTasks = filterTasks();

    if (filteredTasks.length === 0) {
        const message = document.createElement("p");
        message.textContent = "No data found.";
        tasksContainer.appendChild(message);
        return;
    }

    filteredTasks.forEach(task => {

        const expired = getTaskStatus(task) === "Expired";

        const taskCard = document.createElement("div");
        taskCard.className = "task-item";

        // TASK INFORMATION

        const taskInfo = document.createElement("div");
        taskInfo.className = "task-info";

        const title = document.createElement("h3");
        title.textContent = task.title;

        const description = document.createElement("p");
        description.textContent = task.description || "No description";

        // TASK DETAILS

        const details = document.createElement("div");
        details.className = "task-meta";

        const priority = document.createElement("span");
        priority.className = "priority-badge";
        priority.textContent = "Priority: " + task.priority;

        const date = document.createElement("span");
        date.className = "task-date";

        date.textContent = task.due_date
            ? "Due Date: " + normalizeDate(task.due_date)
            : "Due Date: Not set";

        const status = document.createElement("span");
        status.className = "task-status";

        if (expired) {
            status.textContent = "Task Expired";
            status.classList.add("expired-status");

        } else if (task.status === "Completed") {
            status.textContent = "✓ Completed";
            status.classList.add("completed-status");

        } else {
            status.textContent = "Pending";
            status.classList.add("pending-status");
        }

        details.append(priority, date, status);
        taskInfo.append(title, description, details);

        // ACTION BUTTONS

        const actions = document.createElement("div");
        actions.className = "task-actions";

        const completeBtn = document.createElement("button");
        completeBtn.className = "complete-btn";

        completeBtn.textContent =
            task.status === "Completed" ? "Undo" : "Complete";

        const editBtn = document.createElement("button");
        editBtn.className = "edit-btn";
        editBtn.textContent = "Edit";

        const deleteBtn = document.createElement("button");
        deleteBtn.className = "delete-btn";
        deleteBtn.textContent = "Delete";

        // EXPIRED TASK RULES

        if (expired) {
            completeBtn.disabled = true;
            editBtn.disabled = true;
        }

        // BUTTON EVENTS

        completeBtn.addEventListener("click", () => {
            toggleComplete(task);
        });

        editBtn.addEventListener("click", () => {
            editTask(task);
        });

        deleteBtn.addEventListener("click", () => {
            deleteTask(task.id);
        });

        actions.append(completeBtn, editBtn, deleteBtn);

        taskCard.append(taskInfo, actions);

        if (task.status === "Completed") {
            taskCard.classList.add("completed");
        }

        if (expired) {
            taskCard.classList.add("expired");
        }

        tasksContainer.appendChild(taskCard);
    });
}


// UPDATE DASHBOARD STATISTICS

function updateStats() {

    const total = allTasks.length;

    const completed = allTasks.filter(
        task => task.status === "Completed"
    ).length;

    const pending = allTasks.filter(
        task => task.status === "Pending"
    ).length;

    document.getElementById("totalTasks").textContent = total;
    document.getElementById("pendingTasks").textContent = pending;
    document.getElementById("completedTasks").textContent = completed;

    updateAnalytics();
}


// UPDATE ANALYTICS

function updateAnalytics() {

    const total = allTasks.length;

    const completed = allTasks.filter(
        task => task.status === "Completed"
    ).length;

    const expired = allTasks.filter(
        task => getTaskStatus(task) === "Expired"
    ).length;

    const pending = allTasks.filter(
        task => getTaskStatus(task) === "Pending"
    ).length;

    const completionPercentage = total === 0
        ? 0
        : Math.round((completed / total) * 100);

    const percentageElement =
        document.getElementById("completionPercentage");

    const progressElement =
        document.getElementById("completionProgress");

    if (percentageElement) {
        percentageElement.textContent = completionPercentage + "%";
    }

    if (progressElement) {
        progressElement.style.width = completionPercentage + "%";
    }

    const expiredElement =
        document.getElementById("expiredTasks");

    if (expiredElement) {
        expiredElement.textContent = expired;
    }

    const pendingCount =
        document.getElementById("pendingChartCount");

    const completedCount =
        document.getElementById("completedChartCount");

    const pendingBar =
        document.getElementById("pendingChartBar");

    const completedBar =
        document.getElementById("completedChartBar");

    if (pendingCount) {
        pendingCount.textContent = pending;
    }

    if (completedCount) {
        completedCount.textContent = completed;
    }

    if (pendingBar) {
        pendingBar.style.width =
            (total === 0 ? 0 : (pending / total) * 100) + "%";
    }

    if (completedBar) {
        completedBar.style.width =
            (total === 0 ? 0 : (completed / total) * 100) + "%";
    }

    // TODAY'S TASKS

    const todayTasksContainer =
        document.getElementById("todayTasks");

    if (todayTasksContainer) {

        todayTasksContainer.replaceChildren();

        const localToday = getLocalDate();

        const todaysTasks = allTasks.filter(task => {
            return normalizeDate(task.due_date) === localToday;
        });

        if (todaysTasks.length === 0) {

            const message = document.createElement("p");
            message.className = "analytics-note";
            message.textContent = "No tasks due today.";

            todayTasksContainer.appendChild(message);

        } else {

            todaysTasks.forEach(task => {

                const item = document.createElement("div");
                item.className = "today-task-item";

                const name = document.createElement("span");
                name.className = "today-task-name";
                name.textContent = task.title;

                const taskStatus = document.createElement("span");
                taskStatus.className = "today-task-status";

                const actualStatus = getTaskStatus(task);

                taskStatus.textContent = actualStatus;

                if (actualStatus === "Completed") {
                    taskStatus.classList.add("completed-status");

                } else if (actualStatus === "Expired") {
                    taskStatus.classList.add("expired-status");

                } else {
                    taskStatus.classList.add("pending-status");
                }

                item.append(name, taskStatus);
                todayTasksContainer.appendChild(item);
            });
        }
    }
}


// SEARCH AND FILTER EVENT LISTENERS

searchTask.addEventListener("input", displayTasks);

// CALENDAR DATE SEARCH EVENT

dateSearch.addEventListener("change", displayTasks);

// CLEAR DATE ALSO REFRESHES RESULTS

statusFilter.addEventListener("change", displayTasks);
priorityFilter.addEventListener("change", displayTasks);
sortTasksSelect.addEventListener("change", displayTasks);


// CREATE TASK

addTaskBtn.addEventListener("click", async () => {

    const title = taskTitle.value.trim();
    const description = taskDescription.value.trim();
    const dueDate = taskDate.value;
    const priority = taskPriority.value;

    if (!title) {
        alert("Please enter task title.");
        return;
    }

    if (!priority) {
        alert("Please select priority.");
        return;
    }

    try {

        const response = await fetch("/tasks", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                title: title,
                description: description,
                due_date: dueDate,
                priority: priority
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || "Task creation failed.");
            return;
        }

        alert("Task created successfully!");

        taskTitle.value = "";
        taskDescription.value = "";
        taskDate.value = "";
        taskPriority.value = "";

        await loadTasks();

    } catch (error) {
        console.error(error);
        alert("Server connection failed.");
    }
});


// EDIT TASK

async function editTask(task) {

    if (isExpired(task)) {
        alert("Expired tasks cannot be edited.");
        return;
    }

    const newTitle = prompt("Enter task title:", task.title);

    if (newTitle === null) return;

    if (!newTitle.trim()) {
        alert("Task title cannot be empty.");
        return;
    }

    const newDescription = prompt(
        "Enter task description:",
        task.description || ""
    );

    if (newDescription === null) return;

    const newDate = prompt(
        "Enter due date (YYYY-MM-DD):",
        normalizeDate(task.due_date)
    );

    if (newDate === null) return;

    const newPriority = prompt(
        "Enter priority (High, Medium, Low):",
        task.priority
    );

    if (newPriority === null) return;

    const priority = newPriority.trim();

    if (!["High", "Medium", "Low"].includes(priority)) {
        alert("Enter High, Medium, or Low.");
        return;
    }

    const dateValue = newDate.trim();

    if (dateValue && !/^\d{4}-\d{2}-\d{2}$/.test(dateValue)) {
        alert("Enter date in YYYY-MM-DD format.");
        return;
    }

    try {

        const response = await fetch(`/tasks/${task.id}`, {

            method: "PUT",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                title: newTitle.trim(),
                description: newDescription,
                due_date: dateValue,
                priority: priority,
                status: task.status
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || "Task update failed.");
            return;
        }

        alert("Task updated successfully!");

        await loadTasks();

    } catch (error) {
        console.error(error);
        alert("Server connection failed.");
    }
}


// COMPLETE OR UNDO TASK

async function toggleComplete(task) {

    if (isExpired(task)) {
        alert("Expired tasks cannot be completed.");
        return;
    }

    const newStatus = task.status === "Completed"
        ? "Pending"
        : "Completed";

    try {

        const response = await fetch(`/tasks/${task.id}`, {

            method: "PUT",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                title: task.title,
                description: task.description || "",
                due_date: normalizeDate(task.due_date),
                priority: task.priority,
                status: newStatus
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || "Status update failed.");
            return;
        }

        await loadTasks();

    } catch (error) {
        console.error(error);
        alert("Server connection failed.");
    }
}


// DELETE TASK

async function deleteTask(taskId) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this task?"
    );

    if (!confirmDelete) return;

    try {

        const response = await fetch(`/tasks/${taskId}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || "Task deletion failed.");
            return;
        }

        alert("Task deleted successfully!");

        await loadTasks();

    } catch (error) {
        console.error(error);
        alert("Server connection failed.");
    }
}


// LOGOUT BUTTON

function addLogoutButton() {

    const headerRight = document.querySelector(".header-right");

    if (!headerRight) return;

    // PREVENT DUPLICATE LOGOUT BUTTON

    if (document.querySelector(".logout-btn")) return;

    const logoutBtn = document.createElement("button");

    logoutBtn.textContent = "Logout";
    logoutBtn.className = "logout-btn";

    logoutBtn.addEventListener("click", async () => {

        const confirmLogout = confirm("Do you want to logout?");

        if (!confirmLogout) return;

        try {

            const response = await fetch("/logout", {
                method: "POST"
            });

            if (response.ok) {
                window.location.href = "/login.html";
            }

        } catch (error) {
            alert("Unable to logout.");
        }
    });

    headerRight.appendChild(logoutBtn);
}


// START APPLICATION

async function startApp() {

    const loggedIn = await checkSession();

    if (!loggedIn) return;

    addLogoutButton();

    await loadTasks();
}

startApp();
