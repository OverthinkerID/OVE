use serde::Serialize;
use std::net::{SocketAddr, TcpStream};
use std::process::{Child, Command};
use std::sync::Mutex;
use std::time::Duration;
use tauri::State;

struct BackendProcessState(Mutex<Option<Child>>);

#[derive(Serialize)]
pub struct DesktopRuntimeInfo {
    pub app_name: String,
    pub version: String,
    pub os: String,
    pub arch: String,
    pub backend_reachable: bool,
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
    if guard.is_some() {
        return Ok("Backend process already managed".to_string());
    }

    let py = python_bin.unwrap_or_else(|| "python3".to_string());
    let child = Command::new(py)
        .args([
            "-m",
            "uvicorn",
            "app.main:app",
            "--app-dir",
            "services/api",
            "--host",
            "127.0.0.1",
            "--port",
            "8765",
        ])
        .spawn()
        .map_err(|e| format!("Failed to spawn local backend: {e}"))?;

    *guard = Some(child);
    Ok("Local backend started".to_string())
}

#[tauri::command]
fn stop_local_backend(state: State<'_, BackendProcessState>) -> Result<String, String> {
    let mut guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = guard.take() {
        let _ = child.kill();
        let _ = child.wait();
        return Ok("Local backend stopped".to_string());
    }
    Ok("No managed backend process".to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(BackendProcessState(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![
            get_desktop_runtime_info,
            start_local_backend,
            stop_local_backend
        ])
        .run(tauri::generate_context!())
        .expect("error while running Overthinker Voice Engine");
}
