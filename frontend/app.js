(() => {
  const apiBase = (window.APP_CONFIG?.apiBaseUrl || "").replace(/\/+$/, "");
  const form = document.querySelector("#todo-form");
  const input = document.querySelector("#todo-title");
  const list = document.querySelector("#todo-list");
  const count = document.querySelector("#todo-count");
  const emptyState = document.querySelector("#empty-state");
  const message = document.querySelector("#message");

  async function request(path, options = {}) {
    const response = await fetch(`${apiBase}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const body = await response.json();
        detail = body.detail || detail;
      } catch {
        // Keep the HTTP status message when the server does not return JSON.
      }
      throw new Error(detail);
    }
    return response.status === 204 ? null : response.json();
  }

  function showError(error) {
    message.textContent = error.message || "Something went wrong. Please try again.";
  }

  function render(todos) {
    list.replaceChildren();
    count.textContent = `${todos.length} ${todos.length === 1 ? "item" : "items"}`;
    emptyState.hidden = todos.length > 0;

    for (const todo of todos) {
      const item = document.createElement("li");
      item.className = `todo-item${todo.done ? " is-done" : ""}`;

      const checkbox = document.createElement("input");
      checkbox.className = "toggle";
      checkbox.type = "checkbox";
      checkbox.checked = todo.done;
      checkbox.setAttribute("aria-label", `Mark "${todo.title}" ${todo.done ? "not done" : "done"}`);
      checkbox.addEventListener("change", () => updateTodo(todo.id, { done: checkbox.checked }));

      const title = document.createElement("span");
      title.className = "todo-title";
      title.textContent = todo.title;

      const remove = document.createElement("button");
      remove.className = "delete-button";
      remove.type = "button";
      remove.textContent = "Delete";
      remove.setAttribute("aria-label", `Delete "${todo.title}"`);
      remove.addEventListener("click", () => deleteTodo(todo.id));

      item.append(checkbox, title, remove);
      list.append(item);
    }
  }

  async function loadTodos() {
    message.textContent = "";
    try {
      render(await request("/todos"));
    } catch (error) {
      showError(error);
    }
  }

  async function updateTodo(id, changes) {
    message.textContent = "";
    try {
      await request(`/todos/${id}`, {
        method: "PATCH",
        body: JSON.stringify(changes),
      });
      await loadTodos();
    } catch (error) {
      await loadTodos();
      showError(error);
    }
  }

  async function deleteTodo(id) {
    message.textContent = "";
    try {
      await request(`/todos/${id}`, { method: "DELETE" });
      await loadTodos();
    } catch (error) {
      showError(error);
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const title = input.value.trim();
    if (!title) return;

    message.textContent = "";
    try {
      await request("/todos", {
        method: "POST",
        body: JSON.stringify({ title }),
      });
      input.value = "";
      await loadTodos();
      input.focus();
    } catch (error) {
      showError(error);
    }
  });

  loadTodos();
})();
