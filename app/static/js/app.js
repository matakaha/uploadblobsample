/**
 * Azure Blob Upload Sample — Frontend Logic
 */
(function () {
    "use strict";

    // DOM elements
    const userNameEl = document.getElementById("user-name");
    const containerSelect = document.getElementById("container-select");
    const uploadArea = document.getElementById("upload-area");
    const uploadPlaceholder = document.getElementById("upload-placeholder");
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const fileListEl = document.getElementById("file-list");
    const uploadBtn = document.getElementById("upload-btn");
    const progressArea = document.getElementById("progress-area");
    const progressText = document.getElementById("progress-text");
    const progressPercent = document.getElementById("progress-percent");
    const progressBar = document.getElementById("progress-bar");
    const fileProgressList = document.getElementById("file-progress-list");
    const uploadResult = document.getElementById("upload-result");
    const listingArea = document.getElementById("listing-area");
    const listingPlaceholder = document.getElementById("listing-placeholder");
    const listingBody = document.getElementById("listing-body");
    const listingEmpty = document.getElementById("listing-empty");
    const reloadBtn = document.getElementById("reload-btn");

    // State
    let selectedFiles = [];
    let currentContainer = null; // { storage_account, container_name }

    // ========== Initialization ==========

    async function init() {
        await loadUser();
        await loadContainers();
        setupEventListeners();
    }

    async function loadUser() {
        try {
            const res = await fetch("/api/user");
            if (!res.ok) throw new Error("Failed to load user");
            const data = await res.json();
            userNameEl.textContent = data.user_name || "Unknown User";
        } catch {
            userNameEl.textContent = "認証情報取得エラー";
        }
    }

    async function loadContainers() {
        try {
            const res = await fetch("/api/containers");
            if (!res.ok) throw new Error("Failed to load containers");
            const data = await res.json();

            containerSelect.innerHTML = '<option value="">-- コンテナを選択 --</option>';
            for (const c of data.containers) {
                const opt = document.createElement("option");
                opt.value = JSON.stringify({
                    storage_account: c.storage_account,
                    container_name: c.container_name,
                });
                opt.textContent = c.display_name;
                containerSelect.appendChild(opt);
            }
            containerSelect.disabled = false;
        } catch {
            containerSelect.innerHTML = '<option value="">コンテナ取得エラー</option>';
        }
    }

    function setupEventListeners() {
        containerSelect.addEventListener("change", onContainerChange);
        reloadBtn.addEventListener("click", onReload);
        uploadBtn.addEventListener("click", onUpload);
        fileInput.addEventListener("change", onFileSelect);

        // Drag & drop
        dropZone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropZone.classList.add("drag-over");
        });
        dropZone.addEventListener("dragleave", () => {
            dropZone.classList.remove("drag-over");
        });
        dropZone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropZone.classList.remove("drag-over");
            if (e.dataTransfer.files.length > 0) {
                addFiles(e.dataTransfer.files);
            }
        });
    }

    // ========== Container Selection ==========

    function onContainerChange() {
        const val = containerSelect.value;
        if (!val) {
            currentContainer = null;
            showUploadArea(false);
            showListingArea(false);
            return;
        }
        currentContainer = JSON.parse(val);
        showUploadArea(true);
        resetUploadState();
        loadListing();
    }

    function showUploadArea(show) {
        uploadArea.style.display = show ? "block" : "none";
        uploadPlaceholder.style.display = show ? "none" : "block";
    }

    function showListingArea(show) {
        listingArea.style.display = show ? "block" : "none";
        listingPlaceholder.style.display = show ? "none" : "block";
        reloadBtn.style.display = show ? "inline-block" : "none";
    }

    // ========== File Selection ==========

    function onFileSelect() {
        if (fileInput.files.length > 0) {
            addFiles(fileInput.files);
        }
    }

    function addFiles(fileList) {
        for (const f of fileList) {
            // Avoid duplicates by name
            if (!selectedFiles.some((sf) => sf.name === f.name)) {
                selectedFiles.push(f);
            }
        }
        renderFileList();
        updateUploadBtn();
        // Reset file input so the same file can be re-selected
        fileInput.value = "";
    }

    function removeFile(index) {
        selectedFiles.splice(index, 1);
        renderFileList();
        updateUploadBtn();
    }

    function renderFileList() {
        fileListEl.innerHTML = "";
        selectedFiles.forEach((f, i) => {
            const div = document.createElement("div");
            div.className = "file-list-item";
            div.innerHTML =
                '<span class="file-name">' + escapeHtml(f.name) + "</span>" +
                '<span class="file-size">' + formatSize(f.size) + "</span>" +
                '<span class="file-remove" data-index="' + i + '">&times;</span>';
            fileListEl.appendChild(div);
        });

        // Bind remove buttons
        fileListEl.querySelectorAll(".file-remove").forEach((btn) => {
            btn.addEventListener("click", function () {
                removeFile(parseInt(this.dataset.index, 10));
            });
        });
    }

    function updateUploadBtn() {
        uploadBtn.disabled = selectedFiles.length === 0 || !currentContainer;
    }

    function resetUploadState() {
        selectedFiles = [];
        fileListEl.innerHTML = "";
        progressArea.style.display = "none";
        uploadResult.style.display = "none";
        updateUploadBtn();
    }

    // ========== File Upload ==========

    function onUpload() {
        if (!currentContainer || selectedFiles.length === 0) return;

        const formData = new FormData();
        for (const f of selectedFiles) {
            formData.append("files", f);
        }

        const url =
            "/api/upload/" +
            encodeURIComponent(currentContainer.storage_account) +
            "/" +
            encodeURIComponent(currentContainer.container_name);

        // Show progress
        progressArea.style.display = "block";
        uploadResult.style.display = "none";
        fileProgressList.innerHTML = "";
        uploadBtn.disabled = true;
        updateProgress(0, "アップロード中...");

        const xhr = new XMLHttpRequest();
        xhr.open("POST", url, true);

        xhr.upload.addEventListener("progress", function (e) {
            if (e.lengthComputable) {
                const pct = Math.round((e.loaded / e.total) * 100);
                updateProgress(pct, "アップロード中...");
            }
        });

        xhr.addEventListener("load", function () {
            if (xhr.status === 200) {
                const result = JSON.parse(xhr.responseText);
                showUploadResult(result);
                updateProgress(100, "完了");
                // Reload listing to show new files
                loadListing();
            } else {
                showUploadError("アップロードに失敗しました (HTTP " + xhr.status + ")");
            }
            uploadBtn.disabled = false;
        });

        xhr.addEventListener("error", function () {
            showUploadError("ネットワークエラーが発生しました");
            uploadBtn.disabled = false;
        });

        xhr.send(formData);
    }

    function updateProgress(pct, label) {
        progressBar.style.width = pct + "%";
        progressPercent.textContent = pct + "%";
        progressText.textContent = label;
    }

    function showUploadResult(result) {
        uploadResult.style.display = "block";
        fileProgressList.innerHTML = "";

        // Show per-file results
        for (const item of result.uploaded) {
            const div = document.createElement("div");
            div.className = "file-progress-item success";
            div.innerHTML =
                "<span>✓ " + escapeHtml(item.blob_name) + "</span>" +
                "<span>" + formatSize(item.size) + "</span>";
            fileProgressList.appendChild(div);
        }
        for (const item of result.errors) {
            const div = document.createElement("div");
            div.className = "file-progress-item error";
            div.innerHTML =
                "<span>✗ " + escapeHtml(item.file_name) + "</span>" +
                "<span>" + escapeHtml(item.error) + "</span>";
            fileProgressList.appendChild(div);
        }

        if (result.total_errors === 0) {
            uploadResult.className = "upload-result success";
            uploadResult.textContent =
                result.total_uploaded + " 件のファイルをアップロードしました。";
        } else if (result.total_uploaded > 0) {
            uploadResult.className = "upload-result partial";
            uploadResult.textContent =
                result.total_uploaded + " 件成功、" + result.total_errors + " 件失敗。";
        } else {
            uploadResult.className = "upload-result error";
            uploadResult.textContent = "すべてのファイルのアップロードに失敗しました。";
        }

        // Clear selected files after upload
        selectedFiles = [];
        renderFileList();
        updateUploadBtn();
    }

    function showUploadError(message) {
        progressArea.style.display = "none";
        uploadResult.style.display = "block";
        uploadResult.className = "upload-result error";
        uploadResult.textContent = message;
    }

    // ========== Container Listing ==========

    async function loadListing() {
        if (!currentContainer) return;

        showListingArea(true);
        listingBody.innerHTML =
            '<tr><td colspan="3" style="text-align:center;padding:20px;"><span class="loading"></span>読み込み中...</td></tr>';
        listingEmpty.style.display = "none";

        const url =
            "/api/containers/" +
            encodeURIComponent(currentContainer.storage_account) +
            "/" +
            encodeURIComponent(currentContainer.container_name) +
            "/list";

        try {
            const res = await fetch(url);
            if (!res.ok) throw new Error("Failed to load listing");
            const data = await res.json();
            renderListing(data.items);
        } catch {
            listingBody.innerHTML =
                '<tr><td colspan="3" class="placeholder-text">一覧の取得に失敗しました</td></tr>';
        }
    }

    function renderListing(items) {
        listingBody.innerHTML = "";

        if (!items || items.length === 0) {
            listingEmpty.style.display = "block";
            return;
        }

        listingEmpty.style.display = "none";

        for (const item of items) {
            const tr = document.createElement("tr");
            const iconClass = item.type === "folder" ? "icon-folder" : "icon-file";
            const sizeText = item.type === "folder" ? "-" : formatSize(item.size);
            tr.innerHTML =
                '<td class="col-icon"><span class="' + iconClass + '"></span></td>' +
                "<td>" + escapeHtml(item.name) + "</td>" +
                '<td class="col-size">' + sizeText + "</td>";
            listingBody.appendChild(tr);
        }
    }

    function onReload() {
        loadListing();
    }

    // ========== Utilities ==========

    function formatSize(bytes) {
        if (bytes == null) return "-";
        if (bytes === 0) return "0 B";
        const units = ["B", "KB", "MB", "GB", "TB"];
        const i = Math.floor(Math.log(bytes) / Math.log(1024));
        const size = (bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 1);
        return size + " " + units[i];
    }

    function escapeHtml(str) {
        const div = document.createElement("div");
        div.appendChild(document.createTextNode(str));
        return div.innerHTML;
    }

    // ========== Start ==========
    document.addEventListener("DOMContentLoaded", init);
})();
