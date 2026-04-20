const API_BASE = 'http://127.0.0.1:8080/api/v1';

let currentProject = null;
let selectedFile = null;
let projects = [];

document.addEventListener('DOMContentLoaded', () => {
    loadProjects();
    setupEventListeners();
});

function setupEventListeners() {
    document.getElementById('createProjectBtn').addEventListener('click', createProject);
    document.getElementById('backToProjects').addEventListener('click', showProjectsList);
    
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    uploadArea.addEventListener('click', () => fileInput.click());
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFileSelect(e.target.files[0]);
        }
    });
    
    document.getElementById('uploadBtn').addEventListener('click', uploadFile);
    document.getElementById('processBtn').addEventListener('click', processFile);
    document.getElementById('refreshChunks').addEventListener('click', loadChunks);
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type}`;
    toast.classList.remove('hidden');
    setTimeout(() => toast.classList.add('hidden'), 3000);
}

async function loadProjects() {
    const projectsList = document.getElementById('projectsList');
    projectsList.innerHTML = '<div class="loading">Loading projects...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/projects`);
        if (response.ok) {
            const data = await response.json();
            projects = data.projects || [];
            renderProjects();
        } else {
            projects = ['default'];
            renderProjects();
        }
    } catch (error) {
        projects = ['default'];
        renderProjects();
    }
}

function renderProjects() {
    const projectsList = document.getElementById('projectsList');
    
    if (projects.length === 0) {
        projectsList.innerHTML = '<p>No projects. Create one to get started!</p>';
        return;
    }
    
    projectsList.innerHTML = projects.map(project => `
        <div class="project-card" onclick="selectProject('${project}')">
            <h3>${project}</h3>
            <p>Click to manage files</p>
        </div>
    `).join('');
}

function createProject() {
    const name = prompt('Enter project name:');
    if (name && name.trim()) {
        if (!projects.includes(name.trim())) {
            projects.push(name.trim());
            renderProjects();
            showToast('Project created!');
        } else {
            showToast('Project already exists!', 'warning');
        }
    }
}

function selectProject(projectName) {
    currentProject = projectName;
    document.getElementById('currentProjectName').textContent = projectName;
    document.getElementById('projectsList').closest('section').classList.add('hidden');
    document.getElementById('projectDetails').classList.remove('hidden');
    loadChunks();
}

function showProjectsList() {
    currentProject = null;
    document.getElementById('projectsList').closest('section').classList.remove('hidden');
    document.getElementById('projectDetails').classList.add('hidden');
}

function handleFileSelect(file) {
    selectedFile = file;
    const uploadArea = document.getElementById('uploadArea');
    uploadArea.querySelector('.upload-content p').textContent = file.name;
    document.getElementById('uploadBtn').disabled = false;
}

async function uploadFile() {
    if (!selectedFile || !currentProject) return;
    
    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';
    
    const formData = new FormData();
    formData.append('file', selectedFile);
    
    try {
        const response = await fetch(`${API_BASE}/data/upload/${currentProject}`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast(`File uploaded! ID: ${data.file_id}`);
            updateFileSelect(data.file_id);
        } else {
            showToast(data.signal || 'Upload failed', 'error');
        }
    } catch (error) {
        showToast('Upload failed: ' + error.message, 'error');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload File';
    }
}

function updateFileSelect(fileId = null) {
    const fileSelect = document.getElementById('fileSelect');
    if (fileId) {
        const option = document.createElement('option');
        option.value = fileId;
        option.textContent = fileId;
        option.selected = true;
        fileSelect.appendChild(option);
        document.getElementById('processBtn').disabled = false;
    }
}

async function processFile() {
    const fileSelect = document.getElementById('fileSelect');
    const fileId = fileSelect.value;
    const chunkSize = parseInt(document.getElementById('chunkSize').value);
    const overlapSize = parseInt(document.getElementById('overlapSize').value);
    
    if (!fileId) {
        showToast('Please select a file first', 'warning');
        return;
    }
    
    const processBtn = document.getElementById('processBtn');
    processBtn.disabled = true;
    processBtn.textContent = 'Processing...';
    
    try {
        const response = await fetch(`${API_BASE}/data/process/${currentProject}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                file_id: fileId,
                chunk_size: chunkSize,
                overlap_size: overlapSize
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast(`Processed! ${data.chunk_count} chunks created`);
            loadChunks();
        } else {
            showToast(data.signal || 'Processing failed', 'error');
        }
    } catch (error) {
        showToast('Processing failed: ' + error.message, 'error');
    } finally {
        processBtn.disabled = false;
        processBtn.textContent = 'Process & Embed';
    }
}

async function loadChunks() {
    if (!currentProject) return;
    
    const chunksContainer = document.getElementById('chunksContainer');
    chunksContainer.innerHTML = '<div class="loading">Loading chunks...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/data/chunks/${currentProject}`);
        const data = await response.json();
        
        if (response.ok && data.chunks.length > 0) {
            chunksContainer.innerHTML = data.chunks.map(chunk => `
                <div class="chunk-item ${chunk.embedding ? 'has-embedding' : ''}">
                    <div class="chunk-id">ID: ${chunk.chunk_id}</div>
                    <div class="chunk-content">${escapeHtml(chunk.content.substring(0, 200))}${chunk.content.length > 200 ? '...' : ''}</div>
                    <div class="chunk-meta">
                        Order: ${chunk.order} | 
                        ${chunk.embedding ? '✓ Embedded' : '○ Not embedded'} |
                        Created: ${new Date(chunk.created_at).toLocaleString()}
                    </div>
                </div>
            `).join('');
        } else {
            chunksContainer.innerHTML = '<p>No chunks found. Upload and process a file first.</p>';
        }
    } catch (error) {
        chunksContainer.innerHTML = '<p class="error">Failed to load chunks</p>';
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
