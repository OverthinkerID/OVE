use serde::Serialize;
use std::net::{SocketAddr, TcpStream};
use std::time::Duration;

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

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![get_desktop_runtime_info])
        .run(tauri::generate_context!())
        .expect("error while running Overthinker Voice Engine");
}
