#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
struct Body {
    p: [f64; 3],
    v: [f64; 3],
    m: f64,
}

fn energy(bodies: &[Body]) -> f64 {
    let mut e = 0.0;
    for (i, b) in bodies.iter().enumerate() {
        e += 0.5 * b.m * b.v.iter().map(|x| x * x).sum::<f64>();
        for c in &bodies[..i] {
            let d2: f64 = (0..3).map(|k| (b.p[k] - c.p[k]).powi(2)).sum();
            e -= b.m * c.m / d2.sqrt();
        }
    }
    e
}

fn advance(bodies: &mut [Body; 5], dt: f64) {
    for i in 0..5 {
        for j in 0..i {
            let mut d = [0.0; 3];
            for k in 0..3 {
                d[k] = bodies[i].p[k] - bodies[j].p[k];
            }
            let d2 = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
            let mag = dt / (d2 * d2.sqrt());
            let (mi, mj) = (bodies[i].m, bodies[j].m);
            for k in 0..3 {
                bodies[i].v[k] -= d[k] * mj * mag;
                bodies[j].v[k] += d[k] * mi * mag;
            }
        }
    }
    for b in bodies.iter_mut() {
        for k in 0..3 {
            b.p[k] += dt * b.v[k];
        }
    }
}

fn main() {
    let mut bodies = [
        Body {
            p: [0.0; 3],
            v: [0.0; 3],
            m: 3.94784176043574320e+01,
        },
        Body {
            p: [
                4.84143144246472090e+00,
                -1.16032004402742839e+00,
                -1.03622044471123109e-01,
            ],
            v: [
                6.06326392995832012e-01,
                2.81198684491626016e+00,
                -2.52183616598876288e-02,
            ],
            m: 3.76936749403897690e-02,
        },
        Body {
            p: [
                8.34336671824457987e+00,
                4.12479856412430479e+00,
                -4.03523417114321381e-01,
            ],
            v: [
                -1.01077434617879236e+00,
                1.82566237123041186e+00,
                8.41576137658415351e-03,
            ],
            m: 1.12863261319687688e-02,
        },
        Body {
            p: [
                1.28943695621391310e+01,
                -1.51111514016986312e+01,
                -2.23307578892655734e-01,
            ],
            v: [
                1.08279100644153536e+00,
                8.68713018169608219e-01,
                -1.08326374013636358e-02,
            ],
            m: 1.72372405705971210e-03,
        },
        Body {
            p: [
                1.53796971148509165e+01,
                -2.59193146099879641e+01,
                1.79258772950371181e-01,
            ],
            v: [
                9.79090732243897976e-01,
                5.94698998647676060e-01,
                -3.47559555040781037e-02,
            ],
            m: 2.03368686992463042e-03,
        },
    ];
    for k in 0..3 {
        let px: f64 = bodies.iter().map(|b| b.v[k] * b.m).sum();
        bodies[0].v[k] = -px / bodies[0].m;
    }
    { flt(energy(&bodies)); text("\n"); }
    for _ in 0..5_000_000 {
        advance(&mut bodies, 0.01);
    }
    { flt(energy(&bodies)); text("\n"); }
}
