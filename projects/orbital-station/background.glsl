#version 330
// 【背景專用】本檔不繪製前景法陣；最終成圖預設仍使用 assets 的調色背景。
// 修改後如何套用，請見 README 的 GLSL 背景章節；RGB 係數越大，該通道越亮。
// 【畫布尺寸】Python 傳入的像素寬高，用來將像素座標正規化。
uniform vec2 resolution;
out vec4 color;
// 【像素主程式】只計算背景顏色；法陣線條、連線和文字由 Python 另行繪製。
void main() {
    // 【座標正規化】像素換成 0～1 範圍；有 y 翻轉的版本用於對齊 SVG 的向下座標。
    vec2 uv = gl_FragCoord.xy / resolution;
    // 【背景中心】uv-.5 置中，1.7778 校正寬高比；調中心可平移光暈。
    vec2 p = (uv - .5) * vec2(1.7778, 1.);
    // 【環境光暈】指數中的係數越大，光暈越集中；改橢圓倍率可調壓扁程度。
    float halo = exp(-dot(p * vec2(1., 1.6), p * vec2(1., 1.6)) * 13.);
    // 【中央亮核】指數衰減係數越大，亮核範圍越小。
    float core = exp(-dot(p, p) * 300.);
    // 【光色組合】第一組 vec3 為底色，halo 與 stem/core 後的 vec3 為各層 RGB 光強。
    vec3 c = vec3(.022, .037, .050) + halo * vec3(.016, .040, .052) +
             core * vec3(.025, .035, .035);
    // 【輸出像素】RGB 為累加光色，alpha=1 表示不透明背景。
    color = vec4(c, 1.);
}
