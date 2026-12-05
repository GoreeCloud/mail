// SPDX-License-Identifier: GPL-3.0-or-later
use std::process::Command;
#[test]
fn doctor_is_truthful() {
    let out = Command::new(env!("CARGO_BIN_EXE_gc-mail"))
        .arg("doctor")
        .output()
        .unwrap();
    assert!(out.status.success());
    let text = String::from_utf8(out.stdout).unwrap();
    assert!(text.contains("network: not implemented") && text.contains("in-memory only"));
}
#[test]
fn synthetic_fixture_runs() {
    let out = Command::new(env!("CARGO_BIN_EXE_gc-mail"))
        .arg("fixture")
        .output()
        .unwrap();
    assert!(out.status.success());
    assert!(String::from_utf8(out.stdout)
        .unwrap()
        .contains("Synthetic fixture passed"));
}
#[test]
fn unsupported_commands_do_not_echo_input() {
    let out = Command::new(env!("CARGO_BIN_EXE_gc-mail"))
        .args(["send", "sensitive-fixture"])
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    assert!(!String::from_utf8_lossy(&out.stderr).contains("sensitive-fixture"));
}
