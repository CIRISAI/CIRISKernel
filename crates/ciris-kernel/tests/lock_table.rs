//! The lock's classes (`seat::LOCK_CLASSES`) against the ruled table (`data/lock_table.tsv`, one row a family, CC 4.5.13): each class
//! that names a family says "may conclude" exactly where the file says `free` or `exempt`, and "stopped" where it says `stopped`; a
//! `by_act` family is read by its label. A class turned against the file is caught.

use ciris_kernel::seat::LOCK_CLASSES;

fn table() -> Vec<Vec<String>> {
    let path = format!("{}/../../data/lock_table.tsv", env!("CARGO_MANIFEST_DIR"));
    std::fs::read_to_string(&path)
        .unwrap_or_else(|e| panic!("{path}: {e}"))
        .lines()
        .filter(|l| !l.trim().is_empty() && !l.starts_with('#'))
        .skip(1)
        .map(|l| l.split('\t').map(String::from).collect())
        .collect()
}

fn value(t: &[Vec<String>], fam: &str, label: Option<&str>) -> Option<String> {
    let r = t.iter().find(|r| r[0] == fam)?;
    if r[1] != "by_act" {
        return Some(r[1].clone());
    }
    r[2].split("; ").find_map(|p| {
        let (l, v) = p.split_once('=')?;
        label.is_some_and(|x| l.contains(x)).then(|| v.to_string())
    })
}

fn problems(flip: Option<&str>) -> Vec<String> {
    let t = table();
    let mut out = Vec::new();
    for c in LOCK_CLASSES {
        let Some((fam, label)) = c.family else { continue };
        let may = if flip == Some(c.class) { !c.may_conclude } else { c.may_conclude };
        match value(&t, fam, label) {
            None => out.push(format!("{}: no row or label for {fam}", c.class)),
            Some(v) => {
                if matches!(v.as_str(), "free" | "exempt") != may {
                    out.push(format!("{}: the file says {v}", c.class));
                }
            }
        }
    }
    out
}

#[test]
fn the_classes_agree_with_the_file_and_a_turned_class_is_caught() {
    assert_eq!(problems(None), Vec::<String>::new());
    let mut caught = 0;
    for c in LOCK_CLASSES.iter().filter(|c| c.family.is_some()) {
        assert!(!problems(Some(c.class)).is_empty(), "{} turned and not caught", c.class);
        caught += 1;
    }
    assert!(caught >= 10);
}
