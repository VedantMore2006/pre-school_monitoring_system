/**
 * Preschool Spatial Monitoring System - Day 1 MVP Frontend Controller
 * Pure Vanilla JavaScript (Framework-free)
 */

// Application State
const state = {
  tunnelUrl: localStorage.getItem('ps_tunnel_url') || '',
  isConnected: false,
  selectedFile: null,
  currentTaskId: null,
  pollTimer: null,
  isProcessing: false,
};

// DOM Elements
const elements = {
  tunnelUrlInput: document.getElementById('tunnelUrlInput'),
  connectTunnelBtn: document.getElementById('connectTunnelBtn'),
  tunnelStatusDot: document.getElementById('tunnelStatusDot'),
  connectionStatusChip: document.getElementById('connectionStatusChip'),

  dropZone: document.getElementById('dropZone'),
  videoFileInput: document.getElementById('videoFileInput'),
  fileCard: document.getElementById('fileCard'),
  fileName: document.getElementById('fileName'),
  fileSize: document.getElementById('fileSize'),
  clearFileBtn: document.getElementById('clearFileBtn'),

  uploadProgressBlock: document.getElementById('uploadProgressBlock'),
  uploadProgressBar: document.getElementById('uploadProgressBar'),
  uploadProgressPercent: document.getElementById('uploadProgressPercent'),

  processProgressBlock: document.getElementById('processProgressBlock'),
  processProgressBar: document.getElementById('processProgressBar'),
  processProgressPercent: document.getElementById('processProgressPercent'),
  processStatusLabel: document.getElementById('processStatusLabel'),
  processFrameCount: document.getElementById('processFrameCount'),
  processFps: document.getElementById('processFps'),

  startProcessBtn: document.getElementById('startProcessBtn'),
  cancelProcessBtn: document.getElementById('cancelProcessBtn'),

  emptyPlaceholder: document.getElementById('emptyPlaceholder'),
  annotatedVideoPlayer: document.getElementById('annotatedVideoPlayer'),
  downloadVideoBtn: document.getElementById('downloadVideoBtn'),

  kidsCountVal: document.getElementById('kidsCountVal'),
  adultsCountVal: document.getElementById('adultsCountVal'),
  totalFramesVal: document.getElementById('totalFramesVal'),
  processingTimeVal: document.getElementById('processingTimeVal'),

  logTerminal: document.getElementById('logTerminal'),
  clearLogsBtn: document.getElementById('clearLogsBtn'),
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  if (state.tunnelUrl) {
    elements.tunnelUrlInput.value = state.tunnelUrl;
    testBackendConnection(state.tunnelUrl);
  }
  setupEventListeners();
});

// Setup UI Event Listeners
function setupEventListeners() {
  // Tunnel connection
  elements.connectTunnelBtn.addEventListener('click', () => {
    let url = elements.tunnelUrlInput.value.trim();
    if (!url) {
      appendLog('Please enter a valid Cloudflare Tunnel URL.', 'warning');
      return;
    }
    url = url.replace(/\/+$/, ''); // Strip trailing slash
    state.tunnelUrl = url;
    localStorage.setItem('ps_tunnel_url', url);
    testBackendConnection(url);
  });

  // Drag and drop video upload
  elements.dropZone.addEventListener('click', () => elements.videoFileInput.click());
  
  elements.dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.dropZone.classList.add('dragover');
  });

  elements.dropZone.addEventListener('dragleave', () => {
    elements.dropZone.classList.remove('dragover');
  });

  elements.dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.dropZone.classList.remove('dragover');
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  });

  elements.videoFileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileSelected(e.target.files[0]);
    }
  });

  elements.clearFileBtn.addEventListener('click', resetFileSelection);

  // Run pipeline button
  elements.startProcessBtn.addEventListener('click', startPipeline);

  // Cancel processing button
  elements.cancelProcessBtn.addEventListener('click', cancelProcessing);

  // Clear terminal logs
  elements.clearLogsBtn.addEventListener('click', () => {
    elements.logTerminal.innerHTML = '';
    appendLog('Logs cleared.', 'info');
  });
}

// Format file size helper
function formatBytes(bytes, decimals = 2) {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

// Append formatted log in terminal
function appendLog(message, type = 'info') {
  const ts = new Date().toLocaleTimeString();
  const line = document.createElement('div');
  line.className = `log-line log-${type}`;
  line.innerHTML = `<span class="log-ts">[${ts}]</span> ${message}`;
  elements.logTerminal.appendChild(line);
  elements.logTerminal.scrollTop = elements.logTerminal.scrollHeight;
}

// Test Backend Connection
async function testBackendConnection(url) {
  setConnectionStatus('connecting');
  appendLog(`Testing connection to ${url}...`, 'info');

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 7000);

    const response = await fetch(`${url}/health`, {
      method: 'GET',
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (response.ok) {
      const data = await response.json();
      setConnectionStatus('connected');
      appendLog(`Connected to Google Colab Backend (Device: ${data.device || 'T4 GPU'}, Status: ${data.status})`, 'success');
      updateStartButtonState();
    } else {
      throw new Error(`HTTP ${response.status}`);
    }
  } catch (err) {
    setConnectionStatus('disconnected');
    appendLog(`Connection failed: ${err.message}. Ensure Colab cell is running and Cloudflare Tunnel is open.`, 'error');
    updateStartButtonState();
  }
}

function setConnectionStatus(status) {
  elements.tunnelStatusDot.className = 'tunnel-status-indicator ' + (status === 'connected' ? 'connected' : status === 'connecting' ? 'connecting' : '');
  
  if (status === 'connected') {
    state.isConnected = true;
    elements.connectionStatusChip.textContent = 'Colab Online';
    elements.connectionStatusChip.className = 'status-chip online';
  } else if (status === 'connecting') {
    state.isConnected = false;
    elements.connectionStatusChip.textContent = 'Connecting...';
    elements.connectionStatusChip.className = 'status-chip';
  } else {
    state.isConnected = false;
    elements.connectionStatusChip.textContent = 'Disconnected';
    elements.connectionStatusChip.className = 'status-chip';
  }
}

// Handle File Selection
function handleFileSelected(file) {
  if (!file.type.startsWith('video/') && !file.name.match(/\.(mp4|avi|mov|mkv|webm)$/i)) {
    appendLog(`Invalid file type: ${file.name}. Please upload a video file.`, 'error');
    return;
  }

  state.selectedFile = file;
  elements.fileName.textContent = file.name;
  elements.fileSize.textContent = formatBytes(file.size);

  elements.dropZone.classList.add('hidden');
  elements.fileCard.classList.remove('hidden');

  appendLog(`Loaded video file: ${file.name} (${formatBytes(file.size)})`, 'info');
  updateStartButtonState();
}

function resetFileSelection() {
  state.selectedFile = null;
  elements.videoFileInput.value = '';
  elements.dropZone.classList.remove('hidden');
  elements.fileCard.classList.add('hidden');
  elements.uploadProgressBlock.classList.add('hidden');
  updateStartButtonState();
}

function updateStartButtonState() {
  elements.startProcessBtn.disabled = !(state.isConnected && state.selectedFile && !state.isProcessing);
}

// Start CV Pipeline: Upload & Poll
async function startPipeline() {
  if (!state.selectedFile || !state.isConnected) return;

  state.isProcessing = true;
  updateStartButtonState();
  elements.startProcessBtn.classList.add('hidden');
  elements.cancelProcessBtn.classList.remove('hidden');

  // Reset metrics & UI
  resetTelemetryDisplay();
  elements.uploadProgressBlock.classList.remove('hidden');
  elements.processProgressBlock.classList.add('hidden');
  setUploadProgress(0);

  appendLog(`Starting upload for ${state.selectedFile.name}...`, 'info');

  try {
    const taskId = await uploadVideoWithProgress(state.selectedFile);
    state.currentTaskId = taskId;
    appendLog(`Video uploaded successfully. Task ID: ${taskId}`, 'success');

    // Switch to processing progress tracking
    elements.uploadProgressBlock.classList.add('hidden');
    elements.processProgressBlock.classList.remove('hidden');
    elements.processStatusLabel.textContent = 'Initializing YOLOv8 Pose & ByteTrack...';
    setProcessingProgress(0, 0, 0, 0);

    // Poll for status
    startPolling(taskId);
  } catch (err) {
    appendLog(`Upload failed: ${err.message}`, 'error');
    stopProcessing();
  }
}

// Upload file using XMLHttpRequest for accurate upload progress
function uploadVideoWithProgress(file) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append('file', file);
    const modeEl = document.getElementById('modeSelect');
    formData.append('mode', modeEl ? modeEl.value : 'balanced');

    xhr.open('POST', `${state.tunnelUrl}/api/v1/process`, true);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) {
        const percent = Math.round((e.loaded / e.total) * 100);
        setUploadProgress(percent);
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const res = JSON.parse(xhr.responseText);
          resolve(res.task_id);
        } catch (e) {
          reject(new Error('Invalid response from server'));
        }
      } else {
        reject(new Error(`Server error (${xhr.status}): ${xhr.responseText || xhr.statusText}`));
      }
    };

    xhr.onerror = () => reject(new Error('Network error during video upload.'));
    xhr.ontimeout = () => reject(new Error('Video upload timed out.'));

    xhr.send(formData);
  });
}

function setUploadProgress(percent) {
  elements.uploadProgressBar.style.width = `${percent}%`;
  elements.uploadProgressPercent.textContent = `${percent}%`;
}

function setProcessingProgress(percent, currentFrame, totalFrames, fps) {
  elements.processProgressBar.style.width = `${percent}%`;
  elements.processProgressPercent.textContent = `${percent}%`;
  if (totalFrames > 0) {
    elements.processFrameCount.textContent = `Frame: ${currentFrame} / ${totalFrames}`;
  }
  if (fps > 0) {
    elements.processFps.textContent = `Speed: ${fps.toFixed(1)} fps`;
  }
}

// Poll Task Status
function startPolling(taskId) {
  if (state.pollTimer) clearInterval(state.pollTimer);

  state.pollTimer = setInterval(async () => {
    try {
      const response = await fetch(`${state.tunnelUrl}/api/v1/status/${taskId}`);
      if (!response.ok) {
        throw new Error(`Status check HTTP ${response.status}`);
      }

      const data = await response.json();
      handleTaskStatusUpdate(data);
    } catch (err) {
      appendLog(`Status polling error: ${err.message}`, 'warning');
    }
  }, 1000);
}

function handleTaskStatusUpdate(data) {
  const { status, progress, current_frame, total_frames, fps, result, message, error } = data;

  if (status === 'processing') {
    elements.processStatusLabel.textContent = message || 'Processing frames...';
    setProcessingProgress(progress || 0, current_frame || 0, total_frames || 0, fps || 0);

    // Live log special milestone phases (e.g. ffmpeg re-encoding)
    if (message && message.includes('Re-encoding') && !state._loggedEncoding) {
      appendLog('Frame processing complete. Re-encoding video to browser-streamable H.264 (please wait a few seconds)...', 'info');
      state._loggedEncoding = true;
    }

    // Live update metrics if available in intermediate payload
    if (data.live_counts) {
      elements.kidsCountVal.textContent = data.live_counts.kids ?? '--';
      elements.adultsCountVal.textContent = data.live_counts.adults ?? '--';
    }
  } else if (status === 'completed') {
    clearInterval(state.pollTimer);
    setProcessingProgress(100, total_frames, total_frames, fps || 0);
    appendLog('Inference & H.264 rendering completed successfully!', 'success');
    
    displayResults(result);
    stopProcessing();
  } else if (status === 'failed') {
    clearInterval(state.pollTimer);
    appendLog(`Pipeline error: ${error || 'Unknown failure in Colab'}`, 'error');
    stopProcessing();
  }
}

// Display Processed Results
function displayResults(result) {
  if (!result) return;

  // Counts & metrics
  elements.kidsCountVal.textContent = result.counts?.kids ?? 0;
  elements.adultsCountVal.textContent = result.counts?.adults ?? 0;
  elements.totalFramesVal.textContent = result.total_frames ?? '--';
  elements.processingTimeVal.textContent = `Runtime: ${(result.processing_time_sec || 0).toFixed(1)}s (${(result.avg_fps || 0).toFixed(1)} FPS)`;

  // Video Preview & Direct Download
  const downloadUrl = `${state.tunnelUrl}${result.download_url}`;
  
  elements.annotatedVideoPlayer.src = downloadUrl;
  elements.annotatedVideoPlayer.classList.remove('hidden');
  elements.emptyPlaceholder.classList.add('hidden');

  elements.downloadVideoBtn.href = downloadUrl;
  elements.downloadVideoBtn.setAttribute('download', `annotated_${state.selectedFile?.name || 'preschool.mp4'}`);
  elements.downloadVideoBtn.classList.remove('hidden');

  appendLog(`Processed video ready for preview and download: ${result.filename}`, 'success');
}

// Stop / Reset Processing UI
function stopProcessing() {
  state.isProcessing = false;
  if (state.pollTimer) clearInterval(state.pollTimer);
  elements.startProcessBtn.classList.remove('hidden');
  elements.cancelProcessBtn.classList.add('hidden');
  updateStartButtonState();
}

// Cancel Current Task
async function cancelProcessing() {
  if (!state.currentTaskId) {
    stopProcessing();
    return;
  }

  appendLog(`Cancelling task ${state.currentTaskId}...`, 'warning');
  try {
    await fetch(`${state.tunnelUrl}/api/v1/cancel/${state.currentTaskId}`, { method: 'POST' });
  } catch (e) {
    // ignore
  }
  stopProcessing();
}

function resetTelemetryDisplay() {
  elements.kidsCountVal.textContent = '--';
  elements.adultsCountVal.textContent = '--';
  elements.totalFramesVal.textContent = '--';
  elements.processingTimeVal.textContent = 'Runtime: -- s';
  elements.annotatedVideoPlayer.pause();
  elements.annotatedVideoPlayer.src = '';
  elements.annotatedVideoPlayer.classList.add('hidden');
  elements.emptyPlaceholder.classList.remove('hidden');
  elements.downloadVideoBtn.classList.add('hidden');
}
