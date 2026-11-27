use std::env;
use std::error::Error;
use std::path::{Path, PathBuf};
use std::process::Command;

const BUF_MODULE: &str = "buf.build/forgetaboutitapp/protobufs:v0.1.3";

fn collect_proto_files(dir: &Path, files: &mut Vec<PathBuf>) -> Result<(), Box<dyn Error>> {
    for entry in std::fs::read_dir(dir)? {
        let path = entry?.path();
        if path.is_dir() {
            collect_proto_files(&path, files)?;
        } else if path.extension().is_some_and(|extension| extension == "proto") {
            files.push(path);
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    println!("cargo:rerun-if-changed=build.rs");

    let out_dir = PathBuf::from(env::var_os("OUT_DIR").ok_or("OUT_DIR is not set")?);
    let proto_dir = out_dir.join("protobufs");
    std::fs::create_dir_all(&proto_dir)?;

    let status = Command::new("buf")
        .args(["export", BUF_MODULE, "--output"])
        .arg(&proto_dir)
        .status()
        .map_err(|error| {
            format!("failed to run Buf CLI; install buf to build protobufs: {error}")
        })?;
    if !status.success() {
        return Err(format!("buf export {BUF_MODULE} failed with {status}").into());
    }

    let mut proto_files = Vec::new();
    collect_proto_files(&proto_dir, &mut proto_files)?;
    if proto_files.is_empty() {
        return Err(format!("buf export {BUF_MODULE} contained no .proto files").into());
    }

    prost_build::Config::new()
        .btree_map(["."])
        .compile_protos(&proto_files, &[proto_dir])?;
    Ok(())
}
