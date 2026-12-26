/* Tiny 360 viewer: one WebGL quad, equirectangular photo, drag / touch / wheel / keys. No dependencies. */
(function () {
  function Pano(canvas) {
    var gl = canvas.getContext("webgl", { antialias: false, alpha: false });
    this.ok = !!gl; if (!gl) return;
    this.c = canvas; this.gl = gl; this.yaw = 0; this.pitch = 0; this.fov = 80; this.auto = true; this.ready = false;
    var vs = "attribute vec2 p;varying vec2 v;void main(){v=p;gl_Position=vec4(p,0.,1.);}";
    var fs = "precision mediump float;varying vec2 v;uniform sampler2D t;uniform float yaw,pitch,tf,asp;" +
      "void main(){vec3 r=normalize(vec3(v.x*asp*tf,v.y*tf,-1.));float cp=cos(pitch),sp=sin(pitch);" +
      "r=vec3(r.x,r.y*cp-r.z*sp,r.y*sp+r.z*cp);float cy=cos(yaw),sy=sin(yaw);r=vec3(r.x*cy+r.z*sy,r.y,-r.x*sy+r.z*cy);" +
      "float lon=atan(r.x,-r.z),lat=asin(clamp(r.y,-1.,1.));gl_FragColor=texture2D(t,vec2(lon/6.2831853+.5,.5-lat/3.1415927));}";
    function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }
    var pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(pr); gl.useProgram(pr);
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    var l = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
    this.u = { yaw: gl.getUniformLocation(pr, "yaw"), pitch: gl.getUniformLocation(pr, "pitch"), tf: gl.getUniformLocation(pr, "tf"), asp: gl.getUniformLocation(pr, "asp") };
    this.tex = gl.createTexture(); this._bind();
  }
  var P = Pano.prototype;
  P._bind = function () {
    var self = this, c = this.c, down = null;
    c.addEventListener("pointerdown", function (e) { down = { x: e.clientX, y: e.clientY }; self.auto = false; c.setPointerCapture(e.pointerId); });
    c.addEventListener("pointermove", function (e) {
      if (!down) return; var k = self.fov / c.clientHeight * Math.PI / 180;
      self.yaw -= (e.clientX - down.x) * k; self.pitch += (e.clientY - down.y) * k;
      self.pitch = Math.max(-1.45, Math.min(1.45, self.pitch)); down = { x: e.clientX, y: e.clientY };
    });
    c.addEventListener("pointerup", function () { down = null; }); c.addEventListener("pointercancel", function () { down = null; });
    c.addEventListener("wheel", function (e) { e.preventDefault(); self.fov = Math.max(40, Math.min(100, self.fov + e.deltaY * 0.05)); self.auto = false; }, { passive: false });
    c.addEventListener("keydown", function (e) {
      var m = { ArrowLeft: [-0.12, 0], ArrowRight: [0.12, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key];
      if (m) { self.yaw += m[0]; self.pitch = Math.max(-1.45, Math.min(1.45, self.pitch + m[1])); self.auto = false; e.preventDefault(); }
      if (e.key === "+" || e.key === "=") self.fov = Math.max(40, self.fov - 6); if (e.key === "-") self.fov = Math.min(100, self.fov + 6);
    });
  };
  P.load = function (src, yaw0, done) {
    var self = this, gl = this.gl, img = new Image(); this.ready = false; this.yaw = (yaw0 || 0) * Math.PI / 180; this.pitch = 0; this.fov = 80; this.auto = true;
    img.onload = function () {
      gl.bindTexture(gl.TEXTURE_2D, self.tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      self.ready = true; if (done) done(); self.start();
    };
    img.onerror = function () { if (done) done(false); };
    img.src = src;
  };
  P.start = function () {
    if (this.running) return; this.running = true; var self = this, gl = this.gl, last = 0;
    (function loop(t) {
      if (!self.running) return;
      var dpr = Math.min(window.devicePixelRatio || 1, 2), w = Math.round(self.c.clientWidth * dpr), h = Math.round(self.c.clientHeight * dpr);
      if (self.c.width !== w || self.c.height !== h) { self.c.width = w; self.c.height = h; gl.viewport(0, 0, w, h); }
      if (self.auto && !self.reduce) self.yaw += (t - last) * 0.00003 * 1.0; last = t;
      gl.uniform1f(self.u.yaw, self.yaw); gl.uniform1f(self.u.pitch, self.pitch);
      gl.uniform1f(self.u.tf, Math.tan(self.fov * Math.PI / 360)); gl.uniform1f(self.u.asp, w / h);
      if (self.ready) gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      requestAnimationFrame(loop);
    })(0);
  };
  P.stop = function () { this.running = false; };
  window.Pano = Pano;
})();
