#version 330
// 【背景專用】本檔不繪製前景法陣；最終成圖預設仍使用 assets 的調色背景。
// 修改後如何套用，請見 README 的 GLSL 背景章節；RGB 係數越大，該通道越亮。
// 【畫布尺寸】Python 傳入的像素寬高，用來將像素座標正規化。
uniform vec2 resolution;
// 【行星位置】每筆 xy 為設計座標、z 為法陣半徑；共含太陽與八大行星。
uniform vec4 bodies[9];
// 【光譜模型】450/550/650 nm 的藝術用相對權重，不是實測光譜。
uniform vec3 vis[9];
// 【互補配色】Python 計算的 RGB，供每個行星周圍星雲使用。
uniform vec3 complement[9];
out vec4 color;
// 【固定雜訊種子函數】把座標映射為重現性數值；改常數會改整片雲紋。
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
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
    float a = .5, v = 0.;
    mat2 m = mat2(.8, .6, -.6, .8);
    for (int i = 0; i < 6; i++) {
        v += a * noise(p);
        p = m * p * 2.03 + 17.;
        a *= .5;
    }
    return v;
}
// 【像素主程式】只計算背景顏色；法陣線條、連線和文字由 Python 另行繪製。
void main() {
    // 【座標正規化】像素換成 0～1 範圍；有 y 翻轉的版本用於對齊 SVG 的向下座標。
    vec2 uv = gl_FragCoord.xy / resolution;
    uv.y = 1. - uv.y;
    // 【設計座標與雲紋比例】1600×900 對齊 Python；7,2.6 控制噪聲橫縱尺度。
    vec2 xy = uv * vec2(1600, 900), p = uv * vec2(7., 2.6);
    // 【雲紋扭曲】低頻雜訊作座標偏移，避免雲層規則排列。
    vec2 warp = vec2(fbm(p * 1.7), fbm(p * 1.7 + 41.));
    // 【兩種細節尺度】n 為主雲氣，fine 為細紋；warp 倍率越大扭曲越強。
    float n = fbm(p * 2.4 + warp * 3.5), fine = fbm(p * 9. + warp * 4.);
    // 【主雲帶構圖】.53 是縱向中心、.19 是起伏幅度、7.2 是橫向週期。
    float spine = .53 + .19 * sin(uv.x * 7.2 - 1.1);
    // 【主雲帶寬度】.20 越大，雲層在垂直方向分布越廣。
    float band = exp(-pow((uv.y - spine) / .20, 2.));
    // 【主雲量】.23 為密度門檻；降低門檻可讓星雲更飽滿。
    float cloud = pow(max(n - .23, 0.), 2.) * band;
    vec3 localColor = vec3(0.);
    float weightSum = 0.;
    for (int i = 0; i < 9; i++) {
        // 【局部配色範圍】150 是基本半徑，行星半徑乘 .65 擴大影響範圍。
        float reach = 150. + bodies[i].z * .65;
        float distanceToBody = length(xy - bodies[i].xy);
        // 【配色權重】離行星越遠權重越小；1.5 越大，色彩越局限在該行星附近。
        float w = exp(-pow(distanceToBody / reach, 2.) * 1.5) + .00001;
        if (i == 0)
            w *= .50;
        localColor += complement[i] * w;
        weightSum += w;
    }
    // 【顏色正規化】除以總權重，將多顆行星的互補色平順混合。
    localColor /= weightSum;
    vec3 neb = localColor * .64;
    // 【背景底色及主雲亮度】vec3 是底色；3.1 控制主星雲的光強。
    vec3 c = vec3(.009, .015, .025) + cloud * neb * 3.1;
    c += pow(max(fine - .49, 0.), 2.) * band * mix(localColor, vec3(.7), .35) * 1.1;
    // Independent cloud decks, ionized-looking filaments and dark dust lanes.
    // 【第二層雲氣】獨立座標偏移形成與主層不同的細節。
    float n2 = fbm(p * 3.1 + vec2(warp.y, -warp.x) * 4.8 + 37.);
    float n3 = fbm(p * 6.2 + warp * 2.7 + 83.);
    // 【副雲帶】.42 為中心、.22 為起伏、.26 為寬度；與主雲帶交疊產生層次。
    float band2 = exp(-pow((uv.y - (.42 + .22 * cos(uv.x * 8.3))) / .26, 2.));
    float deck = pow(max(n2 - .26, 0.), 2.) * band2;
    // 【副層色彩】混合較暗色與平方色，增加同色系深淺變化。
    vec3 deckColor = mix(localColor * .65, localColor * localColor, .25);
    // 【副層亮度】2.7 增大時第二層雲氣更明顯。
    c += deck * deckColor * 2.7;
    // 【細絲輪廓】接近雜訊 .51 的區域發亮；9 控制帶寬，冪次 5 控制銳利度。
    float filaments =
        pow(max(1. - abs(n3 - .51) * 9., 0.), 5.) * pow(max(n2 - .38, 0.), 2.);
    // 【細絲色光】混入淺色提高發光感，1.5 控制強度。
    c += filaments * mix(localColor, vec3(.78), .25) * 1.5;
    // 【暗塵遮蔽】.65 越大，暗紋越深；用乘法壓暗已有光色。
    c *= 1. - .65 * pow(fbm(p * 4. + 9.), 3.);
    for (int i = 0; i < 9; i++) {
        // 【行星光暈局部座標】以法陣半徑正規化，因此光暈會隨行星大小縮放。
        vec2 q = (xy - bodies[i].xy) / bodies[i].z;
        float d = length(q), theta = atan(q.y, q.x);
        vec3 rgb = complement[i];
        // 【光譜重心】用 VIS 權重計算藝術用平均波長，供波紋頻率映射。
        float lambda_mean =
            dot(vis[i], vec3(450, 550, 650)) / (vis[i].x + vis[i].y + vis[i].z);
        // 【波紋頻率】8 為底頻、.065 為光譜敏感度；增大會產生更密的徑向波紋。
        float freq = 8. + (lambda_mean - 450.) * .065;
        // 【光暈波形】結合徑向頻率、五次角向週期及雜訊，形成不完全規則的亮環。
        float wave = .5 + .5 * sin(d * freq + 5. * theta + fbm(q * 3.) * 3.);
        // 【柔光範圍】1.7 越大光暈越小；.05 與 .025 是基本亮度及波動量。
        float aura = exp(-d * d * 1.7) * (.05 + .025 * wave);
        c += rgb * aura;
        // 【細亮環】.74 為相對半徑、.035 為厚度、.15 為光強。
        c += rgb * .15 * exp(-pow((d - .74) / .035, 2.)) * (.3 + .7 * wave);
        if (i == 0)
            c += complement[i] * .10 * exp(-d * d * .8);
    }
    // 【邊角層次】乘上柔和暗角，讓視線集中於畫面中段。
    c *= .72 + .28 * pow(16. * uv.x * (1. - uv.x) * uv.y * (1. - uv.y), .25);
    // 【輸出像素】RGB 為累加光色，alpha=1 表示不透明背景。
    color = vec4(c, 1.);
}
