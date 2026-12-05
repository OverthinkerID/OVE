use serde::Serialize;
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::Mutex;
use std::time::Duration;
use tauri::{Manager, RunEvent, State};

struct BackendProcessState(Mutex<Option<Child>>);

#[derive(Serialize)]
pub struct DesktopRuntimeInfo {
    pub app_name: String,
    pub version: String,
    pub os: String,
    pub arch: String,
    pub backend_reachable: bool,
}

fn resolve_workspace_root() -> Option<PathBuf> {
    let mut dir = std::env::current_dir().ok()?;
    for _ in 0..6 {
        if dir.join("services").join("api").join("app").join("main.py").exists() {
            return Some(dir);
        }
        if !dir.pop() {
            break;
        }
    }
    None
}

fn resolve_python_bin(root: &Option<PathBuf>, requested: Option<String>) -> String {
    if let Some(bin) = requested {
        if !bin.trim().is_empty() {
            return bin;
        }
    }
    if let Some(ref base) = root {
        let unix_venv = base.join(".venv").join("bin").join("python");
        if unix_venv.exists() {
            return unix_venv.to_string_lossy().to_string();
        }
        let win_venv = base.join(".venv").join("Scripts").join("python.exe");
        if win_venv.exists() {
            return win_venv.to_string_lossy().to_string();
        }
    }
    if cfg!(target_os = "windows") {
        "python".to_string()
    } else {
        "python3".to_string()
    }
}

#[tauri::command]
fn get_desktop_runtime_info() -> DesktopRuntimeInfo {
    let addr: SocketAddr = "127.0.0.1:8765".parse().expect("valid local socket addr");
    let backend_reachable = TcpStream::connect_timeout(&addr, Duration::from_millis(500)).is_ok();

    DesktopRuntimeInfo {
        app_name: "Overthinker Voice Engine".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        os: std::env::consts::OS.to_string(),
        arch: std::env::consts::ARCH.to_string(),
        backend_reachable,
    }
}

#[tauri::command]
fn start_local_backend(
    python_bin: Option<String>,
    state: State<'_, BackendProcessState>,
) -> Result<String, String> {
    let addr: SocketAddr = "127.0.0.1:8765".parse().expect("valid local socket addr");
    if TcpStream::connect_timeout(&addr, Duration::from_millis(250)).is_ok() {
        return Ok("Backend already running".to_string());
    }

    let mut guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(ref mut child) = *guard {
        if matches!(child.try_wait(), Ok(None)) {
            return Ok("Backend process already managed".to_string());
        }
        *guard = None;
    }

    let workspace_root = resolve_workspace_root();
    let py = resolve_python_bin(&workspace_root, python_bin);

    let mut cmd = Command::new(py);
    cmd.args([
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        "services/api",
        "--host",
        "127.0.0.1",
        "--port",
        "8765",
    ]);
    if let Some(ref root) = workspace_root {
        cmd.current_dir(root);
    }

    let child = cmd
        .spawn()
        .map_err(|e| format!("Failed to spawn local backend: {e}"))?;

    *guard = Some(child);
    Ok("Local backend started".to_string())
}

#[tauri::command]
fn stop_local_backend(state: State<'_, BackendProcessState>) -> Result<String, String> {
    let mut guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = guard.take() {
        if matches!(child.try_wait(), Ok(None)) {
            let _ = child.kill();
        }
        let _ = child.wait();
        return Ok("Local backend stopped".to_string());
    }
    Ok("No managed backend process".to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .manage(BackendProcessState(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![
            get_desktop_runtime_info,
            start_local_backend,
            stop_local_backend
        ])
        .build(tauri::generate_context!())
        .expect("error while building Overthinker Voice Engine");

    app.run(|app_handle, event| {
        if let RunEvent::Exit = event {
            let child_opt = {
                let state = app_handle.state::<BackendProcessState>();
                state.0.lock().ok().and_then(|mut guard| guard.take())
            };
            if let Some(mut child) = child_opt {
                if matches!(child.try_wait(), Ok(None)) {
                    let _ = child.kill();
                }
                let _ = child.wait();
            }
        }
    });
}
