# 커스텀 공간 드럼 만들기

Apple Vision Pro로 주변 물체를 추적하고, 그 위에 가상의 타격면을 띄워 공간 드럼을 만듭니다. 예제에서는 Magic Keyboard 위의 초록색 타격면을 검지로 위에서 아래로 통과하면 키보드 위치에서 Wood Block 소리가 납니다.

본편은 Apple이 미리 학습한 Magic Keyboard용 Reference Object로 시작합니다. 물체 추적 결과에 타격면을 붙이고 검지의 움직임을 물체 기준 좌표에서 판정하는 코드를 살펴봅니다. 선택 실습에서는 Create ML로 내 물체의 Reference Object를 만들어 앱에 추가합니다.

**웹 튜토리얼:** [https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/](https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/)

> **최근에 무엇이 바뀌었나요?** 2026년 10월 타격 안정성·양손 연주·설정 UI·자동 테스트 업데이트는 [`UPDATE_NOTES.md`](UPDATE_NOTES.md)에서 변경 전후 비교와 함께 확인할 수 있습니다.

## Magic Keyboard 예제를 실기기에서 실행할 때

- Xcode 27과 visionOS 27 SDK를 설치한 Apple Silicon Mac
- visionOS 27 이상의 페어링된 Apple Vision Pro
- Apple 공식 샘플과 외형이 맞는 Magic Keyboard

Object Tracking과 Hand Tracking 실기기 결과는 Simulator에서 검증할 수 없습니다. Simulator는 창 UI와 일반 RealityKit 콘텐츠 확인에만 사용하세요.

Vision Pro가 없다면 장비 설정을 건너뛰고 [키보드에 타격면 붙이기](https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/02-trackobjects/)에서 시작하세요. 다음 장에서는 도식과 좌표 예시로 타격 판정을 읽을 수 있습니다.

## Magic Keyboard로 실행하기

1. [Apple 공식 샘플 ZIP](https://docs-assets.developer.apple.com/published/d76adf975589/ExploringObjectTrackingWithARKit.zip)을 풀고 `Reference Objects/Apple_Magic_Keyboard.referenceobject`를 이 저장소의 `SpatialObjectDrums/Resources/ReferenceObjects/` 폴더로 복사합니다. 파일 이름은 그대로 둡니다.
2. [SpatialObjectDrums.xcodeproj](SpatialObjectDrums.xcodeproj)를 열고 Signing Team과 Apple Vision Pro를 선택해 실행합니다.
3. **Start Drumming**을 누르고 손 추적과 주변 공간 접근을 허용합니다. 키보드 윗면 가까이에 초록색 면이 나타나는지 확인하세요.

직접 복사하는 대신 저장소 루트에서 아래 명령으로 설치할 수도 있습니다. 자동 설치는 고정한 Apple ZIP의 SHA-512와 Xcode 27 `referenceobjectc` 호환성을 검사합니다.

```sh
make install-magic-keyboard
```

Apple 문서는 샘플이 대응하는 Magic Keyboard의 정확한 세대와 치수를 명시하지 않습니다. 조명, 가림, 권한을 확인한 뒤에도 인식되지 않으면 해당 실물의 USDZ로 Reference Object를 만들어 보세요. [Apple의 Object Tracking 샘플 문서](https://developer.apple.com/documentation/visionos/exploring_object_tracking_with_arkit)

## 자신의 Reference Object 학습하기

다른 물체를 추적하려면 [선택 실습에서 Create ML로 Reference Object를 만듭니다](https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/04-trainreferenceobject/). 같은 과정의 명령줄 옵션도 아래에 정리했습니다.

학습 전에 다음 항목을 먼저 확인합니다.

1. USDZ가 실제 물체의 형상, 재질과 표면 특징을 충분히 재현하는가
2. 모델의 절대 치수가 실물과 일치하는가
3. +Y 위쪽과 front 방향이 실제 사용 자세와 일치하는가
4. 필요한 viewing angle만 선택했는가
5. 비슷한 물체를 Objects to Avoid에 추가해야 하는가

정지된 탁상 물체는 `standard`와 `upright`를 우선 출발점으로 사용합니다. 물체가 모든 방향으로 회전하지 않는다면 불필요한 viewing angle을 제외하고, 비슷한 물체와 혼동된다면 Create ML의 **Objects to Avoid**에 그 물체의 USDZ를 추가합니다.

```sh
./Scripts/train_reference_object.sh \
  --source /path/to/MyObject.usdz \
  --output SpatialObjectDrums/Resources/ReferenceObjects/MyObject.referenceobject \
  --mode standard \
  --viewing-angle upright
```

`extended`는 더 많은 학습 데이터와 큰 모델을 사용해 가장 높은 추적 품질을 목표로 하지만, 학습 시간과 프레임당 실행 비용도 커집니다. 특히 손에 들고 움직이는 물체를 visionOS 27의 high-frame-rate tracking으로 추적할 때 우선 검토하고, 정지 물체에서는 실제 테스트 결과가 Standard보다 나을 때 선택합니다.

학습 스크립트는 결과를 임시 폴더에 만든 뒤 Xcode 27 `referenceobjectc` 검증에 성공한 경우에만 지정한 출력 경로에 복사합니다. 기존 결과를 덮어쓸 때는 `--force`를 명시해야 합니다.

비슷한 물체 하나를 negative example로 함께 학습하려면 위 명령에 `--avoid /path/to/SimilarObject.usdz`를 추가합니다. 여러 negative example이나 반복 학습 프로젝트를 관리할 때는 Create ML 앱의 **Objects to Avoid**와 프로젝트 저장 기능을 사용하세요.

## 구현 구조

- `DrumAppModel.swift`: Reference Object 로드, ARKitSession, Object/Hand Anchor update
- `TrackedDrum.swift`: Magic Keyboard 바운딩 박스, 가상 타격면, 공간 음향과 opacity 피드백
- `HitDetector.swift`: 프레임 시간, 이동 거리와 하강 속도를 반영하는 순수 타격 판정
- `DrumTuning.swift`: 타격면 높이, 최소 속도, 연타 간격과 표시 설정
- `DrumProfile.swift`: Reference Object 이름과 Wood Block 음원 연결
- `DrumRealityView.swift`: RealityView 생명주기와 상태 오버레이
- `SpatialObjectDrums.docc`: Magic Keyboard 본편 세 장과 Create ML 선택 실습

## DocC 작성과 검증

### Xcode에서 보기

처음 클론한 저장소라면 위 방법으로 공식 파일을 설치합니다. 그다음 Xcode 27에서 **Product > Build Documentation**을 선택합니다. Developer Documentation 창에서 **커스텀 공간 드럼 만들기**를 열면 본편과 선택 실습을 볼 수 있습니다.

브라우저에서 빠르게 미리 보려면 저장소 루트에서 다음 명령을 실행하고 터미널에 표시되는 로컬 주소를 엽니다.

```sh
make preview-docc
```

기본 `8080` 포트를 다른 프로그램이 사용 중이면 `DOCC_PREVIEW_PORT=8081 make preview-docc`처럼 포트를 바꿀 수 있습니다.

### 웹에서 바로 보기

`main` 브랜치의 앱과 DocC 빌드가 성공하면 GitHub Pages에 자동 배포됩니다.

- 공개 URL: [https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/](https://hmuzn.github.io/2026TechMap_tutorial/tutorials/spatialobjectdrums/)
- 기능 브랜치와 Pull Request: 빌드 검증만 수행
- `main` 브랜치: 검증 후 공개 사이트 갱신

### GitHub Actions 결과 내려받기

각 브랜치의 **Validate visionOS 27 App and DocC** 실행은 렌더링된 `SpatialObjectDrums-DocC` 아티팩트를 30일 동안 보관합니다. 저장소의 **Actions > 해당 실행 > Artifacts**에서 내려받고, 안에 있는 `SpatialObjectDrums.doccarchive.zip`까지 압축을 풀어 `SpatialObjectDrums.doccarchive`를 Xcode 27로 열 수 있습니다.

```sh
make sync-docc-code
make validate
```

코드 패널은 실행한 프로젝트의 완성 파일을 보여줍니다. `previousFile` 비교를 이용해 각 단계의 설명에 대응하는 줄을 강조합니다. `make sync-docc-code`로 코드 패널을 갱신하세요. `project.yml`을 편집하거나 자체 Reference Object를 새로 포함할 때는 XcodeGen을 설치하고 `make project`로 프로젝트를 재생성할 수 있습니다.

DocC의 기본 데스크톱 렌더러는 빠른 스크롤로 활성선을 건너뛰면 이전 STEP을 유지할 수 있고, STEP이 바뀌어도 긴 코드 파일의 첫 강조 행까지 코드 패널을 자동으로 이동하지 않습니다. `make preview-docc`로 여는 브라우저 미리보기와 공개 Pages 아티팩트는 화면 높이 35% 지점에 가장 가까운 STEP을 스크롤할 때마다 다시 계산하고, 활성 STEP의 강조 구간이 코드 패널 안에 보이도록 최소한으로 이동합니다. 오른쪽 코드 패널 위에서 세로로 스크롤해도 페이지의 다음·이전 STEP으로 진행하며, 전체 코드를 따로 살펴볼 때는 코드 패널의 스크롤 막대를 직접 드래그할 수 있습니다. 모바일 레이아웃은 DocC가 기본 제공하는 강조 구간 미리보기를 그대로 사용합니다. Xcode의 Developer Documentation 창은 내장 렌더러를 사용하므로 이 웹 전용 스크롤 보정 없이 STEP별 강조만 표시합니다.

Finder의 공식 ZIP 파일, Xcode 26.6의 리소스 목록, Create ML 6.2의 템플릿과 학습 설정을 실제 화면으로 캡처했습니다. Create ML 설정 화면의 3D 오브젝트는 조작 위치와 치수를 설명하는 예시 모델입니다. 추적과 타격 그림은 코드의 동작을 설명하는 도식입니다.

Xcode에서 **Product > Build Documentation**을 선택해 최종 렌더링을 확인하세요. Pull Request에서는 빌드만 검증하고, 공개 Pages 배포는 `main`의 검증이 성공했을 때만 실행합니다.

## 안정성 검증

타격 판정은 ARKit과 분리된 `HitDetector`로 구현해 정상 하향 통과, 역방향 이동, 영역 밖 통과, 느린 움직임, 오래되거나 비정상적으로 큰 좌표 변화를 단위 테스트합니다. 앱의 **연주 감도 설정**에서 타격면 높이, 최소 타격 속도, 양손별 연타 간격과 타격면 표시 여부를 실물·사용자에 맞게 조절할 수 있습니다.

GitHub Actions는 Xcode 27에서 자동 설치와 ZIP 수동 설치를 별도 체크아웃으로 빌드하고, DocC의 장·섹션·단계 및 이미지와 코드 강조가 아카이브에 들어 있는지 검사합니다. 기기에서 추적·타격·음향을 확인할 때는 기존 체크리스트를 사용할 수 있습니다. [자동 검증 기록](https://github.com/hmuzn/2026TechMap_tutorial/actions/workflows/validate-docc.yml) · [실기기 체크리스트](TESTING.md)

## Apple 샘플 라이선스

Magic Keyboard Reference Object는 Apple 공식 샘플에서 사용자가 직접 내려받으며 [Apple 샘플 라이선스](ThirdParty/Apple-ExploringObjectTracking-LICENSE.txt)가 적용됩니다. 해당 바이너리는 `.gitignore`로 커밋 대상에서 제외합니다.

## 출처와 프로젝트 라이선스

뮤와 퓨라의 프로젝트는 Magic Keyboard의 추적 결과에 타격면을 붙이고, 검지의 통과를 공간 음향과 시각 피드백으로 연결합니다. Apple은 사전 학습된 Magic Keyboard Reference Object와 ARKit 물체 추적 예제를 제공합니다. [프로젝트 작성 이력](https://github.com/hmuzn/2026TechMap_tutorial/commits/main/) · [Apple 샘플 문서](https://developer.apple.com/documentation/visionos/exploring_object_tracking_with_arkit)

이 저장소에는 프로젝트 전체에 적용되는 별도의 오픈 소스 라이선스가 아직 선언되어 있지 않습니다. 공개 열람은 코드, 문서, 이미지 또는 오디오의 재사용 허가를 의미하지 않습니다. Apple이 제공하는 샘플과 Reference Object에는 위의 별도 Apple 라이선스가 적용됩니다.
