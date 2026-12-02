import Foundation
import simd

struct HitDetector: Sendable {
    let boundsMin: SIMD3<Float>
    let boundsMax: SIMD3<Float>
    let hitPlaneY: Float

    func intensity(
        from previous: SIMD3<Float>,
        to current: SIMD3<Float>,
        elapsedSeconds: Float,
        tuning: DrumTuning
    ) -> Float? {






















        let speedRange = max(tuning.maximumStrikeSpeed - tuning.minimumStrikeSpeed, .ulpOfOne)
        return min(max((downwardSpeed - tuning.minimumStrikeSpeed) / speedRange, 0), 1)
    }
}
