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
        guard elapsedSeconds > 0,
            elapsedSeconds <= tuning.maximumSampleInterval
        else { return nil }

        let movement = current - previous
        let distance = simd_length(movement)
        guard distance <= tuning.maximumSampleDistance else { return nil }















        let speedRange = max(tuning.maximumStrikeSpeed - tuning.minimumStrikeSpeed, .ulpOfOne)
        return min(max((downwardSpeed - tuning.minimumStrikeSpeed) / speedRange, 0), 1)
    }
}
