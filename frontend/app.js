const $ = (id) => document.getElementById(id);
let selected = null;
let csrfToken = "";
let busy = false;

async function api(path, method = "GET", body) {
  const headers = {};
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(`/api/${path}`, {
    method, headers, mode: "same-origin", credentials: "same-origin",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `요청 실패 (${response.status})`);
  return data;
}

async function perform(action) {
  if (busy) return;
  busy = true;
  $("status").textContent = "";
  document.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  try { await action(); }
  catch (error) { $("status").textContent = error.message; }
  finally {
    busy = false;
    document.querySelectorAll("button").forEach((button) => { button.disabled = false; });
  }
}

async function loadPosts() {
  const data = await api("posts/");
  $("posts").replaceChildren();
  if (!data.posts.length) $("posts").textContent = "아직 게시글이 없습니다.";
  for (const post of data.posts) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = post.title;
    button.disabled = busy;
    button.addEventListener("click", () => perform(() => showPost(post.id)));
    const date = document.createElement("time");
    date.dateTime = post.created_at;
    date.textContent = new Date(post.created_at).toLocaleString("ko-KR");
    item.append(button, date);
    $("posts").append(item);
  }
}

async function showPost(id) {
  selected = await api(`posts/${id}/`);
  $("editor").hidden = true;
  $("detail").hidden = false;
  $("post-title").textContent = selected.title;
  $("post-content").textContent = selected.content;
  $("post-date").textContent = `작성: ${new Date(selected.created_at).toLocaleString("ko-KR")} / 수정: ${new Date(selected.updated_at).toLocaleString("ko-KR")}`;
}

function edit(post) {
  selected = post;
  $("detail").hidden = true;
  $("editor").hidden = false;
  $("editor-heading").textContent = post ? "글 수정" : "글 작성";
  $("title").value = post ? post.title : "";
  $("content").value = post ? post.content : "";
  $("title").focus();
}

$("new-post").addEventListener("click", () => edit(null));
$("edit-post").addEventListener("click", () => edit(selected));
$("cancel").addEventListener("click", () => {
  $("editor").hidden = true;
  $("detail").hidden = !selected;
});
$("post-form").addEventListener("submit", (event) => {
  event.preventDefault();
  perform(async () => {
    const body = { title: $("title").value.trim(), content: $("content").value.trim() };
    if (!body.title || !body.content) throw new Error("제목과 내용을 입력하세요.");
    const post = await api(selected ? `posts/${selected.id}/` : "posts/", selected ? "PUT" : "POST", body);
    await showPost(post.id);
    await loadPosts();
    $("status").textContent = "저장했습니다.";
  });
});
$("delete-post").addEventListener("click", () => {
  if (!selected || !window.confirm("게시글을 삭제하시겠습니까?")) return;
  perform(async () => {
    await api(`posts/${selected.id}/`, "DELETE");
    selected = null;
    $("detail").hidden = true;
    await loadPosts();
    $("status").textContent = "삭제했습니다.";
  });
});
perform(async () => {
  csrfToken = (await api("csrf/")).csrfToken;
  await loadPosts();
});
