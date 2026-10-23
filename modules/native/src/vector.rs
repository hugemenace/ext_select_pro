// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

pub fn vector_subtract(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

pub fn vector_add(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}

pub fn vector_scale(a: [f64; 3], factor: f64) -> [f64; 3] {
    [a[0] * factor, a[1] * factor, a[2] * factor]
}

pub fn vector_dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

pub fn vector_cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

pub fn vector_length(a: [f64; 3]) -> f64 {
    (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]).sqrt()
}

// A vector shorter than this has no direction.
const MIN_NORMALIZE_LENGTH: f64 = 1e-10;

pub fn vector_normalize(a: [f64; 3]) -> Option<[f64; 3]> {
    let length = vector_length(a);
    if length < MIN_NORMALIZE_LENGTH {
        return None;
    }

    Some([a[0] / length, a[1] / length, a[2] / length])
}

pub fn vector_angle(a: [f64; 3], b: [f64; 3]) -> f64 {
    let dot = vector_dot(a, b).clamp(-1.0, 1.0);
    dot.acos()
}

pub fn vector_zero() -> [f64; 3] {
    [0.0, 0.0, 0.0]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn vectors_add_subtract_and_scale_by_component() {
        assert_eq!(vector_add([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]), [5.0, 7.0, 9.0]);
        assert_eq!(vector_subtract([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]), [-3.0, -3.0, -3.0]);
        assert_eq!(vector_scale([1.0, -2.0, 3.0], 2.0), [2.0, -4.0, 6.0]);
        assert_eq!(vector_zero(), [0.0, 0.0, 0.0]);
    }

    #[test]
    fn the_cross_product_follows_the_right_hand_rule() {
        assert_eq!(vector_cross([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]), [0.0, 0.0, 1.0]);
        assert_eq!(vector_cross([0.0, 1.0, 0.0], [1.0, 0.0, 0.0]), [0.0, 0.0, -1.0]);
        assert_eq!(vector_dot([1.0, 2.0, 3.0], [4.0, -5.0, 6.0]), 12.0);
    }

    #[test]
    fn a_vector_too_short_to_have_a_direction_does_not_normalize() {
        assert_eq!(vector_length([3.0, 4.0, 0.0]), 5.0);
        assert_eq!(vector_normalize([3.0, 4.0, 0.0]), Some([0.6, 0.8, 0.0]));
        assert_eq!(vector_normalize([MIN_NORMALIZE_LENGTH / 10.0, 0.0, 0.0]), None);
    }

    // Rounding can leave the dot product of two unit vectors just outside -1 to 1, where `acos` gives NaN.
    #[test]
    fn the_angle_between_unit_vectors_is_clamped() {
        let slightly_long = [1.0 + 1e-15, 0.0, 0.0];

        assert_eq!(vector_angle([1.0, 0.0, 0.0], slightly_long), 0.0);
        assert_eq!(
            vector_angle([1.0, 0.0, 0.0], [-1.0 - 1e-15, 0.0, 0.0]),
            std::f64::consts::PI
        );
        assert!((vector_angle([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]) - std::f64::consts::FRAC_PI_2).abs() < 1e-12);
    }
}
