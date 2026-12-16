"use strict";

const state = {
    token: "",
    username: "",
};

const elOrigin = document.getElementById("client-origin");
const elApiBase = document.getElementById("api-base");
const elSessionUser = document.getElementById("session-user");
const elSessionToken = document.getElementById("session-token");
const elBooksTbody = document.getElementById("books-tbody");
const elLastRequest = document.getElementById("last-request");
const elLastStatus = document.getElementById("last-status");
const elStatusBadge = document.getElementById("http-status-badge");
const elOutput = document.getElementById("http-output");

elOrigin.textContent = window.location.origin;

function apiUrl(path) {
    return elApiBase.value.replace(/\/+$/, "") + path;
}

function maskToken(token) {
    if (!token) {
        return "[ninguno]";
    }
    if (token.length <= 8) {
        return "••••••••";
    }
    return token.slice(0, 4) + "••••••••••••" + token.slice(-4);
}

function updateSessionView() {
    if (!state.token) {
        elSessionUser.textContent = "ANÓNIMO (sin token)";
        elSessionToken.textContent = "[ninguno]";
        return;
    }
    elSessionUser.textContent = state.username ? "@" + state.username : "Token manual/inválido";
    elSessionToken.textContent = maskToken(state.token);
}

function sanitizeForDisplay(data) {
    if (data && typeof data === "object" && "token" in data) {
        return { ...data, token: maskToken(String(data.token)) };
    }
    return data;
}

function renderHttpResult(method, url, statusText, payload) {
    elLastRequest.textContent = `${method} ${url}`;
    elLastStatus.textContent = statusText;
    elStatusBadge.textContent = `[ ${statusText} ]--+`;
    if (typeof payload === "string") {
        elOutput.textContent = payload;
    } else {
        elOutput.textContent = JSON.stringify(sanitizeForDisplay(payload), null, 2);
    }
}

async function callApi(method, path, body = null, includeAuth = true) {
    const url = apiUrl(path);
    const headers = {};
    if (body !== null) {
        headers["Content-Type"] = "application/json";
    }
    if (includeAuth && state.token) {
        headers["Authorization"] = `Token ${state.token}`;
    }

    try {
        const response = await fetch(url, {
            method,
            headers,
            body: body !== null ? JSON.stringify(body) : undefined,
        });

        const rawText = await response.text();
        let data = rawText;
        if (rawText) {
            try {
                data = JSON.parse(rawText);
            } catch (_err) {
                data = rawText;
            }
        } else {
            data = "(sin contenido)";
        }

        renderHttpResult(method, url, `${response.status} ${response.statusText}`, data);
        return { ok: response.ok, status: response.status, data };
    } catch (error) {
        renderHttpResult(
            method,
            url,
            "BLOQUEADO / ERROR DE RED",
            `Error de fetch (posible bloqueo CORS o servidor apagado):\n${error.message}\n\nRevisa DevTools (Console y Network) para ver el detalle de la política CORS.`
        );
        return { ok: false, status: 0, data: null };
    }
}

function renderBooksTable(books) {
    elBooksTbody.textContent = "";

    if (!Array.isArray(books) || books.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 7;
        td.className = "empty-cell";
        td.textContent = "No hay libros privados registrados para este usuario.";
        tr.appendChild(td);
        elBooksTbody.appendChild(tr);
        return;
    }

    for (const libro of books) {
        const tr = document.createElement("tr");
        const cells = [
            String(libro.id),
            libro.titulo,
            String(libro.anio_publicacion),
            libro.isbn,
            libro.estado,
            libro.propietario || "—",
        ];

        for (const text of cells) {
            const td = document.createElement("td");
            td.textContent = text;
            tr.appendChild(td);
        }

        const tdActions = document.createElement("td");

        const btnUseId = document.createElement("button");
        btnUseId.type = "button";
        btnUseId.className = "btn btn-secondary btn-mini";
        btnUseId.textContent = "[ USAR ID ]";
        btnUseId.addEventListener("click", () => {
            document.getElementById("target-id").value = libro.id;
        });

        const btnDelete = document.createElement("button");
        btnDelete.type = "button";
        btnDelete.className = "btn btn-danger btn-mini";
        btnDelete.textContent = "[ BORRAR ]";
        btnDelete.addEventListener("click", async () => {
            const res = await callApi("DELETE", `/api/libros/${libro.id}/`);
            if (res.ok) {
                await listBooks();
            }
        });

        tdActions.appendChild(btnUseId);
        tdActions.appendChild(document.createTextNode(" "));
        tdActions.appendChild(btnDelete);
        tr.appendChild(tdActions);

        elBooksTbody.appendChild(tr);
    }
}

async function listBooks() {
    const res = await callApi("GET", "/api/libros/");
    if (res.ok && Array.isArray(res.data)) {
        renderBooksTable(res.data);
    }
}

document.getElementById("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;

    const res = await callApi("POST", "/api/auth/token/", { username, password }, false);
    if (res.ok && res.data && res.data.token) {
        state.token = res.data.token;
        state.username = res.data.username;
        document.getElementById("login-password").value = "";
        updateSessionView();
        await listBooks();
    }
});

document.getElementById("btn-anonymous").addEventListener("click", () => {
    state.token = "";
    state.username = "";
    updateSessionView();
    renderHttpResult("LOCAL", "—", "ANÓNIMO", "Token limpiado. Las siguientes peticiones se enviarán sin autenticación (P3).");
});

document.getElementById("btn-bad-token").addEventListener("click", () => {
    state.token = "token-invalido-prueba-p3";
    state.username = "";
    updateSessionView();
    renderHttpResult("LOCAL", "—", "TOKEN INVÁLIDO", "Se configuró un token falso para comprobar rechazo 401 en la API (P3).");
});

document.getElementById("btn-list").addEventListener("click", listBooks);

document.getElementById("btn-healthz").addEventListener("click", async () => {
    await callApi("GET", "/healthz/", null, false);
});

document.getElementById("book-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
        titulo: document.getElementById("book-titulo").value,
        anio_publicacion: Number(document.getElementById("book-anio").value),
        isbn: document.getElementById("book-isbn").value,
        estado: document.getElementById("book-estado").value,
    };

    const res = await callApi("POST", "/api/libros/", payload);
    if (res.ok) {
        document.getElementById("book-form").reset();
        await listBooks();
    }
});

document.getElementById("btn-fill-invalid").addEventListener("click", () => {
    document.getElementById("book-titulo").value = "AB";
    document.getElementById("book-anio").value = "1499";
    document.getElementById("book-isbn").value = "123-ABC";
    document.getElementById("book-estado").value = "disponible";
});

function getTargetId() {
    const val = document.getElementById("target-id").value.trim();
    return val ? encodeURIComponent(val) : "";
}

document.getElementById("btn-get-id").addEventListener("click", async () => {
    const id = getTargetId();
    if (!id) return;
    await callApi("GET", `/api/libros/${id}/`);
});

document.getElementById("btn-patch-id").addEventListener("click", async () => {
    const id = getTargetId();
    if (!id) return;
    const titulo = document.getElementById("patch-titulo").value;
    const res = await callApi("PATCH", `/api/libros/${id}/`, { titulo });
    if (res.ok) {
        await listBooks();
    }
});

document.getElementById("btn-delete-id").addEventListener("click", async () => {
    const id = getTargetId();
    if (!id) return;
    const res = await callApi("DELETE", `/api/libros/${id}/`);
    if (res.ok) {
        await listBooks();
    }
});

updateSessionView();
