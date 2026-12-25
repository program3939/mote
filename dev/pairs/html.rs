fn esc(s:&str)->String{ s.replace("&","&amp;").replace("<","&lt;") }
fn row(i:i64)->String{ format!("<tr><td>{}</td><td>{}</td><td>{:.2}</td></tr>\n",i,esc(&format!("item <{}> & co",i%100)),i as f64*1.25) }
fn main(){ let mut s=String::from("<table>\n"); for i in 0..200000 { s+=&row(i); } s+="</table>"; println!("{} {} {}",s.len(),s.find("<td>199999</td>").unwrap(),s.bytes().filter(|&c|c==b'&').count()); }
