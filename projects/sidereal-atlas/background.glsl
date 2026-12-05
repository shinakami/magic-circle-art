#version 330
// 【背景專用】本檔不繪製前景法陣；最終成圖預設仍使用 assets 的調色背景。
// 修改後如何套用，請見 README 的 GLSL 背景章節；RGB 係數越大，該通道越亮。
// 【畫布尺寸】Python 傳入的像素寬高，用來將像素座標正規化。
uniform vec2 resolution;
out vec4 fragColor;
// 【固定雜訊種子函數】把座標映射為重現性數值；改常數會改整片雲紋。
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
// 【平滑雜訊】插值四個格點，提供連續的雲層底紋。
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y);
}
// 【多層雲紋】疊加不同尺度的雜訊；迴圈層數增加細節，a 衰減控制細節強度。
float fbm(vec2 p) {
    float v = 0., a = .5;
    for (int i = 0; i < 6; i++) {
        v += a * noise(p);
        p = mat2(1.6, -1.2, 1.2, 1.6) * p + 2.1;
        a *= .5;
    }
    return v;
}
// 【像素主程式】只計算背景顏色；法陣線條、連線和文字由 Python 另行繪製。
void main() {
    // 【座標正規化】像素換成 0～1 範圍；有 y 翻轉的版本用於對齊 SVG 的向下座標。
    vec2 uv = vec2(gl_FragCoord.x, resolution.y - gl_FragCoord.y) / resolution;
    // 【銀河位置】.574,.49 是中心；1.77778 校正 16:9 比例。
    vec2 p = (uv - vec2(.574, .49)) * vec2(1.77778, 1.);
    // 【盤面旋轉】.38 為弧度角，改值可轉動銀河背景。
    float a = .38;
    vec2 q = mat2(cos(a), -sin(a), sin(a), cos(a)) * p;
    // 【盤面傾斜外觀】.38 控制短軸比例；改大讓銀河看起來較圓。
    q.y /= .38;
    float r = length(q), t = atan(q.y, q.x);
    // 【雲紋尺度】乘 22 形成中尺度雜訊；頻率增大會出現更細碎的紋理。
    float n = fbm(q * 22.);
    // 【旋臂相位】2 控制角向週期、8 控制纏繞、2.7 控制雜訊擾動。
    float phase = t * 2. - 8. * log(r + .055) + n * 2.7;
    // 【旋臂寬度】pow 的 5 越大，亮臂越窄、對比越集中。
    float arm = pow(.5 + .5 * cos(phase), 5.);
    // 【銀河外緣】6.5 越大衰減越快；反向 smoothstep 邊界可能隨驅動有差異，詳見 README。
    float envelope = exp(-r * 6.5) * smoothstep(.67, .40, r);
    // 【雲層密度】底量、旋臂量與雜訊強度相乘，調係數可改雲氣亮暗。
    float cloud = envelope * (.12 + .9 * arm) * (.25 + 1.7 * pow(n, 2.));
    // 【細碎暗塵】較高頻率 63 製造遮蔽紋理；下方 smoothstep 控制透光範圍。
    float dust = fbm(q * 63. + 9.);
    cloud *= smoothstep(.17, .68, dust);
    // 【中央亮核】指數衰減係數越大，亮核範圍越小。
    float core = exp(-r * 35.);
    // 【底色】RGB 三通道分別是紅、綠、藍的光強度。
    vec3 col = vec3(.018, .029, .036);
    // 【主配色】第一組 vec3 為雲層冷色，第二組為亮核暖白；增大通道使該色更亮。
    col += cloud * vec3(.36, .48, .55) + core * vec3(.66, .70, .66);
    // 【廣域柔光】低強度環境光，補足主雲層外的層次。
    col += exp(-r * 9.) * vec3(.018, .027, .035);
    // 【邊角壓暗】.28 控制離畫面中心越遠時的亮度降低幅度。
    col *= 1. - .28 * length(uv - .5);
    // 【輸出像素】背景完全不透明；前景圖樣稍後在 SVG 中疊加。
    fragColor = vec4(col, 1.);
}
