//! Dependency-free Rust proof: raw loopback HTTP, submit job, poll, save WAV.
//! Production Tauri should use a bounded HTTP client and serde instead of this tiny fixture parser.
use std::{io::{Read, Write}, net::TcpStream, time::Duration, path::Path};
fn http(method:&str, path:&str, body:&str)->Result<Vec<u8>,Box<dyn std::error::Error>> {
    let mut s=TcpStream::connect("127.0.0.1:8765")?;
    s.set_read_timeout(Some(Duration::from_secs(20)))?;
    write!(s,"{method} {path} HTTP/1.0\r\nHost: 127.0.0.1:8765\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",body.len())?;
    let mut data=Vec::new();s.read_to_end(&mut data)?;
    let offset=data.windows(4).position(|x|x==b"\r\n\r\n").ok_or("Invalid response")?;
    let head=std::str::from_utf8(&data[..offset])?;
    if !head.starts_with("HTTP/1.1 200") && !head.starts_with("HTTP/1.1 202") {return Err(head.to_string().into())}
    Ok(data[offset+4..].to_vec())
}
fn field<'a>(json:&'a str,key:&str)->Result<&'a str,Box<dyn std::error::Error>> {
    let marker=format!("\"{key}\":\"");let start=json.find(&marker).ok_or("Missing JSON field")?+marker.len();
    Ok(json[start..].split('"').next().ok_or("Invalid JSON field")?)
}
fn main()->Result<(),Box<dyn std::error::Error>> {
    let response=String::from_utf8(http("POST","/synthesize",r#"{"text":"Todos os sistemas estão operacionais.","model_id":"piper-cadu"}"#)?)?;
    let id=field(&response,"id")?;
    for _ in 0..600 {
        let r=String::from_utf8(http("GET",&format!("/jobs/{id}"),"")?)?;
        match field(&r,"status")? {
            "complete"=>{let path=field(&r,"path")?;let wav=http("GET",&format!("/files/{path}"),"")?;
                if !wav.starts_with(b"RIFF"){return Err("Invalid WAV".into())}
                let output=Path::new(env!("CARGO_MANIFEST_DIR")).join("outputs/integration-rust.wav");std::fs::write(&output,&wav)?;println!("{} ({} bytes)",output.display(),wav.len());return Ok(())},
            "failed"|"cancelled"|"interrupted"=>return Err(r.into()),_=>std::thread::sleep(Duration::from_millis(200))
        }
    }
    Err("Voice job timeout".into())
}
