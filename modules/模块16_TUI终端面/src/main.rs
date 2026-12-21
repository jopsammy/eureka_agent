#![allow(dead_code, unused_imports, unused_variables)]

mod app;
mod bridge;
mod control;
mod decision;
mod glue;
mod surface;
mod ui;
mod workspace;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.iter().any(|a| a == "--version" || a == "-V") {
        println!("{} {}", env!("CARGO_PKG_NAME"), env!("CARGO_PKG_VERSION"));
        return;
    }
    if let Err(e) = app::run(args) {
        eprintln!("eureka-tui error: {e}");
        std::process::exit(1);
    }
}
