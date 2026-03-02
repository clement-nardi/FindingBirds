<template>
  <div id="detections-container" v-if="photoTaken && detectionPerformed">
    <div v-if="detections && detections.length">
      <div v-for="(det, idx) in detections" :key="det.id">
        <div
          class="bbox"
          :style="bboxStyle(det.bbox)"
        >
          <span class="bird-label">{{ det.name }}
          <button class="details-btn" @click="showDetails(det)">Détails</button></span>
        </div>
      </div>
    </div>
    <div v-else class="no-detections">
      Aucun oiseau détecté
    </div>

    <div v-if="popupVisible" class="popup-overlay" @click.self="closePopup" tabindex="0">
      <div class="popup">
        <h3>{{selectedDetection.name}}</h3>
        <p><b>Nom détaillé(peu précis) :</b> {{ selectedDetection.precise_name }}</p>
        <p><b>ID :</b> {{ selectedDetection.id }}</p>
        <p><b>BBox :</b> [{{ selectedDetection.bbox ? selectedDetection.bbox.join(', ') : '' }}]</p>
        <button @click="closePopup">Fermer</button>
      </div>
    </div>
  </div>
  
  <div id="camera-container">
    <video v-if="cameraStarted" ref="video" autoplay playsinline id="video"></video>
    <img v-if="photoTaken" :src="photoData" alt="Photo prise" ref="img" @load="$forceUpdate()" />
    <button v-if="!cameraStarted && !photoTaken" id="takePicture" @click="startCamera">Prendre une photo</button>
    <button v-if="cameraStarted || photoTaken" id="close" @click="stopCamera">✖</button>
    <div v-if="cameraStarted" id="btns">
      <button v-if="photoTaken" id="delete-photo" @click="deletePhoto">✖</button>
      <button v-if="!photoTaken" id="takePhoto" @click="takePhoto"></button>
      <button v-if="photoTaken" id="send-photo" @click="sendPhoto"><img src="./send.svg" alt=""></button>
      <div v-if="cameraSupportsZoom && !photoTaken" class="camera-zoom">
        <button class="details-btn" @click.prevent="setCameraZoom(Math.max(cameraZoomMin, cameraZoomCurrent - cameraZoomStep))">−</button>
        <input type="range" :min="cameraZoomMin" :max="cameraZoomMax" :step="cameraZoomStep" :value="cameraZoomCurrent" @input="onZoomInput" />
        <button class="details-btn" @click.prevent="setCameraZoom(Math.min(cameraZoomMax, cameraZoomCurrent + cameraZoomStep))">+</button>
        <div class="zoom-value">{{ cameraZoomCurrent.toFixed(2) }}×</div>
      </div>
    </div>
    <canvas ref="canvas" style="display:none;"></canvas>
  </div>

  <div v-if="loading" id="loading"><p>chargement...</p></div>
  
</template>
<script>
export default {
  data() {
    return {
      videoStream: null,
      useFrontCamera: false,
      photoData: null,
      cameraStarted: false,
      photoTaken: false,
        detectionPerformed: false,
      detections: [],
      // camera hardware zoom support
      cameraSupportsZoom: false,
      cameraZoomMin: 1,
      cameraZoomMax: 1,
      cameraZoomStep: 0.1,
      cameraZoomCurrent: 1,
      popupVisible: false,
      selectedDetection: {},
      loading: false
    };
  },

  methods: {
    async startCamera() {
      this.cameraStarted = true;
      this.photoTaken = false;

      const constraints = {
        video: { facingMode: this.useFrontCamera ? "user" : "environment" },
        audio: false
      };

      try {
        this.videoStream = await navigator.mediaDevices.getUserMedia(constraints);
        this.$refs.video.srcObject = this.videoStream;
        // disable page zoom while camera preview is active
        try { this._disablePageZoom(); } catch (e) {}
        // detect hardware zoom capability
        try {
          const track = this.videoStream.getVideoTracks()[0];
          if (track && typeof track.getCapabilities === 'function') {
            const caps = track.getCapabilities();
            if (caps.zoom) {
              this.cameraSupportsZoom = true;
              this.cameraZoomMin = caps.zoom.min || 1;
              this.cameraZoomMax = caps.zoom.max || 1;
              // use step if provided, else 0.1
              this.cameraZoomStep = caps.zoom.step || 0.1;
              // read current setting if available
              const settings = track.getSettings && track.getSettings();
              this.cameraZoomCurrent = settings && settings.zoom ? settings.zoom : this.cameraZoomMin;
            }
          }
        } catch (e) {
          // ignore capability detection errors
          this.cameraSupportsZoom = false;
        }
        // apply initial camera zoom based on visual/page scale (so pinch/zoom maps to camera)
        try {
          const videoEl = this.$refs.video;
          if (this.cameraSupportsZoom && videoEl) {
            let pageScale = 1;
            try {
              const style = window.getComputedStyle(videoEl);
              const transform = style.transform || style.webkitTransform || 'none';
              if (transform && transform !== 'none') {
                const m = transform.match(/matrix\(([^)]+)\)/);
                if (m && m[1]) {
                  const parts = m[1].split(',').map(s => parseFloat(s.trim()));
                  if (parts.length >= 4 && Number.isFinite(parts[0]) && Number.isFinite(parts[3])) {
                    const sx = parts[0];
                    const sy = parts[3];
                    pageScale = Math.max(1, (Math.abs(sx) + Math.abs(sy)) / 2);
                  }
                }
              }
            } catch (e) { pageScale = 1; }
            try {
              const sizeScale = Math.max(1, videoEl.clientWidth / (videoEl.videoWidth || 1));
              pageScale = Math.max(pageScale, sizeScale);
            } catch (e) {}
            if (pageScale > 1.01) {
              const target = Math.min(this.cameraZoomMax, Math.max(this.cameraZoomMin, this.cameraZoomCurrent * pageScale));
              await this.setCameraZoom(target);
            }
          }
        } catch (e) {}
      } catch (err) {
        alert("Impossible d'accéder à la caméra");
        this.cameraStarted = false;
      }
    },

    stopCamera() {
      // restore page zoom behavior immediately
      try { this._restorePageZoom(); } catch (e) {}

      if (this.videoStream) {
        this.videoStream.getTracks().forEach(t => t.stop());
        this.videoStream = null;
      }

      this.cameraStarted = false;
      this.photoTaken = false;
      this.photoData = null;
      this.detections = [];
      this.detectionPerformed = false;
      this.popupVisible = false;
      this.selectedDetection = {};
      this.cameraSupportsZoom = false;
      this.cameraZoomCurrent = 1;
    },

    // prevent page/site zoom (pinch/ctrl-wheel) while camera preview is active
    _disablePageZoom() {
      const docEl = document.documentElement;
      this._prevTouchAction = docEl.style.touchAction;
      this._prevOverflow = docEl.style.overflow;

      // wheel handler: translate ctrl/meta+wheel into camera zoom adjustments
      this._wheelHandler = (e) => {
        if (e.ctrlKey || e.metaKey || Math.abs(e.deltaY) > 0) {
          e.preventDefault();
          if (!this.cameraSupportsZoom) return;
          const delta = -e.deltaY; // wheel up -> zoom in
          const factor = 1 + (delta * 0.001);
          const target = Math.min(this.cameraZoomMax, Math.max(this.cameraZoomMin, this.cameraZoomCurrent * factor));
          this.setCameraZoom(target);
        }
      };

      // touch pinch handlers: detect two-finger distance changes
      this._touchStartHandler = (e) => {
        if (!e.touches || e.touches.length !== 2) return;
        const t0 = e.touches[0];
        const t1 = e.touches[1];
        this._pinchStartDist = Math.hypot(t1.clientX - t0.clientX, t1.clientY - t0.clientY);
        this._pinchStartZoom = this.cameraZoomCurrent || 1;
      };

      this._touchMoveHandler = (e) => {
        if (!e.touches || e.touches.length !== 2) return;
        e.preventDefault();
        const t0 = e.touches[0];
        const t1 = e.touches[1];
        const dist = Math.hypot(t1.clientX - t0.clientX, t1.clientY - t0.clientY);
        if (!this._pinchStartDist || !this._pinchStartZoom) return;
        const scale = dist / this._pinchStartDist;
        const target = Math.min(this.cameraZoomMax, Math.max(this.cameraZoomMin, this._pinchStartZoom * scale));
        this.setCameraZoom(target);
      };

      this._touchEndHandler = (e) => {
        this._pinchStartDist = null;
        this._pinchStartZoom = null;
      };

      try {
        docEl.style.touchAction = 'none';
        docEl.style.overflow = 'hidden';
        window.addEventListener('wheel', this._wheelHandler, { passive: false });
        window.addEventListener('touchstart', this._touchStartHandler, { passive: false });
        window.addEventListener('touchmove', this._touchMoveHandler, { passive: false });
        window.addEventListener('touchend', this._touchEndHandler, { passive: false });
      } catch (e) {
        // ignore
      }
    },

    _restorePageZoom() {
      const docEl = document.documentElement;
      try {
        docEl.style.touchAction = this._prevTouchAction || '';
        docEl.style.overflow = this._prevOverflow || '';
        if (this._wheelHandler) window.removeEventListener('wheel', this._wheelHandler);
        if (this._touchStartHandler) window.removeEventListener('touchstart', this._touchStartHandler);
        if (this._touchMoveHandler) window.removeEventListener('touchmove', this._touchMoveHandler);
        if (this._touchEndHandler) window.removeEventListener('touchend', this._touchEndHandler);
      } catch (e) {
        // ignore
      }
      this._prevTouchAction = null;
      this._prevOverflow = null;
      this._wheelHandler = null;
      this._touchStartHandler = null;
      this._touchMoveHandler = null;
      this._touchEndHandler = null;
      this._pinchStartDist = null;
      this._pinchStartZoom = null;
    },

    async setCameraZoom(value) {
      if (!this.videoStream) return;
      const track = this.videoStream.getVideoTracks()[0];
      if (!track) return;
      try {
        // prefer simple constraint, fallback to advanced
        const constr = { zoom: value };
        await track.applyConstraints(constr).catch(async () => {
          await track.applyConstraints({ advanced: [{ zoom: value }] });
        });
        this.cameraZoomCurrent = value;
      } catch (e) {
        // applyConstraints may throw on unsupported devices — disable support
        this.cameraSupportsZoom = false;
      }
    },

    onZoomInput(e) {
      const v = Number(e.target.value);
      if (Number.isFinite(v)) this.setCameraZoom(v);
    },

    takePhoto() {
      const video = this.$refs.video;
      const canvas = this.$refs.canvas;

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0);

      this.photoData = canvas.toDataURL("image/webp");
      //this.photoData = "/pleinoiseau.jpg";
      this.photoTaken = true;
      this.detectionPerformed = false;
    },

    deletePhoto() {
      this.photoTaken = false;
      this.photoData = null;
      this.detectionPerformed = false;
    },

    async sendPhoto() {
      if (!this.photoData) return;
      this.loading = true;
      this.detectionPerformed = false;
      const blob = await (await fetch(this.photoData)).blob();
      const formData = new FormData();
      formData.append("file", blob, "photo.webp");

      // Ajout des infos utilisateur
      let user = null;
      try {
        user = JSON.parse(localStorage.getItem('findingBirdsUser'));
      } catch {}
      if (!user || !user.id || !user.group_id) {
        alert("Vous devez être connecté à un groupe pour envoyer une photo.");
        this.loading = false;
        return;
      }
      formData.append("user_id", user.id);
      formData.append("group_id", user.group_id);

      try {
        const res = await fetch("/api/detect", {
          method: "POST",
          body: formData
        });
        const data = await res.json();
        console.log(data);

        // If server says group not found, trigger parent to re-check user connection
        if (data && data.error === 'groupe introuvable') {
          try { localStorage.removeItem('findingBirdsUser'); } catch (e) {}
          this.$emit('user-logged-out');
          alert('Groupe introuvable — vous avez été déconnecté.');
          this.loading = false;
          this.cameraStarted = false;
          return;
        }
        // If server returned a check_user-like response (user/group missing), notify parent to clear localStorage
        if (data && Object.prototype.hasOwnProperty.call(data, 'connected')) {
          if (!data.connected) {
          try { localStorage.removeItem('findingBirdsUser'); } catch (e) {}
          this.$emit('user-logged-out');
          alert('Votre session a été supprimée côté serveur. Vous avez été déconnecté.');
          this.loading = false;
          this.cameraStarted = false;
          return;
          }
        }

        this.detections = data.birds || [];

        // mark that a detection attempt was performed (even if none found)
        this.detectionPerformed = true;

        // Mettre à jour les points côté client si le serveur renvoie des points
        if (typeof data.total_points !== 'undefined') {
          try {
            const stored = JSON.parse(localStorage.getItem('findingBirdsUser')) || null;
            if (stored) {
              stored.point = data.total_points;
              localStorage.setItem('findingBirdsUser', JSON.stringify(stored));
              // émettre un événement pour prévenir le parent
              this.$emit('points-updated', stored.point);
            }
          } catch (e) {
            // ignore
          }
        }

        this.cameraStarted = false;
        this.loading = false;
      } catch {
        alert("Erreur serveur");
        this.loading = false;
        this.detectionPerformed = true;
      }
    },

    bboxStyle(bbox) {
      if (!this.$refs.img) return {};
      const img = this.$refs.img;
      const dispW = img.naturalWidth || img.width;
      const dispH = img.naturalHeight || img.height;
      const scaleX = img.width / dispW;
      const scaleY = img.height / dispH;
      const [x1, y1, x2, y2] = bbox;
      return {
        left: `${x1 * scaleX}px`,
        top: `${y1 * scaleY}px`,
        width: `${(x2 - x1) * scaleX}px`,
        height: `${(y2 - y1) * scaleY}px`,
      };
    },

    showDetails(det) {
      this.selectedDetection = det;
      this.popupVisible = true;
    },
    closePopup() {
      console.log("Closing popup");
      this.popupVisible = false;
    }
  }
};
</script>
<style>
 #send-photo {
   position: relative;
   display: block;
   font-size: 83.8px;
   color: white;
   border: none;
   background: none;
   cursor: pointer;
   padding: 0;
   transition: all 0.3s;
 }

 #send-photo:hover {
   transform: scale(1.1);
 }

 #send-photo img {
   position: relative;
   width: 65px;
   height: auto;
 }

  /* Message affiché lorsqu'aucune détection n'est présente */
  #detections-container {
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 20;
  }

  .no-detections {
    position: absolute;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
    background: rgba(0,0,0,0.65);
    color: #fff;
    padding: 12px 18px;
    border-radius: 10px;
    z-index: 1000;
    font-weight: 600;
    text-align: center;
    box-shadow: 0 6px 18px rgba(0,0,0,0.25);
    pointer-events: none;
  }

 #delete-photo {
   display: block;
   font-size: 83.8px;
   color: white;
   border: none;
   background: none;
   cursor: pointer;
   padding: 0;
   transition: all 0.3s;
 }

 #delete-photo:hover {
   transform: scale(1.1);
 }

 #btns {
   position: fixed;
   bottom: 20px;
   left: 50%;
   transform: translateX(-50%);
   display: flex;
   gap: 50px;
   flex-direction: row;
   z-index: 10;
 }

 img {
   position: fixed;
   top: 0;
   left: 0;
   width: 100vw;
   height: 100vh;
   object-fit: cover;
   display: block;
 }

 #takePhoto {
   display: block;
   padding: 50px 50px;
   font-size: 16px;
   background-color: #ffffff;
   color: white;
   border: none;
   border-radius: 100% !important;
   cursor: pointer;
   border: gray solid 3px;
   transition: all 0.3s;
 }

 #takePhoto:hover {
   background-color: #e0e0e0;
   transform: scale(1.1);
 }

 #close {
   display: block;
   position: fixed;
   top: 10px;
   right: 10px;
   padding: 5px 10px;
   font-size: 20px;
   background-color: rgba(0, 0, 0, 0.5);
   transition: background-color 0.3s;
   color: white;
   border: none;
   border-radius: 5px;
   cursor: pointer;
   z-index: 10;
 }

 #close:hover {
   background-color: rgba(0, 0, 0, 0.7);
 }

 #takePicture {
   padding: 10px 20px;
   font-size: 16px;
   background-color: #4CAF50;
   color: white;
   border: none;
   border-radius: 5px;
   cursor: pointer;
 }

 #takePicture:hover {
   background-color: #45a049;
 }

 #video {
   position: fixed;
   top: 0;
   left: 0;
   width: 100vw;
   height: 100vh;
   object-fit: cover;
   display: block;
   /* garde le ratio tout en remplissant l'écran */
   /* place la vidéo derrière les éléments UI (bouton) */

/* Bounding box styles */
 }
#detections-container {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  pointer-events: none;
  z-index: 20;
}
.bbox {
  position: absolute;
  border: 3px solid #4CAF50;
  border-radius: 0px 8px 8px 8px;
  /* Allow clicks to pass through the bbox container itself so inner controls
     (label / button) remain clickable even when another bbox overlaps. */
  pointer-events: none;
  background: none;
  z-index: 21;
}
/* Enable pointer events for the visible label and its button only */
.bbox .bird-label,
.bbox .details-btn {
  pointer-events: auto;
}
.popup-overlay {
  pointer-events: auto;
}
.bird-label {
  position: absolute;
  top: -1.5em;
  left: -3px;
  background: #4CAF50;
  color: white;
  font-weight: bold;
  padding: 2px 10px;
  border-radius: 6px 6px 0 0;
  font-size: 1.1em;
  z-index: 1000;
}
.details-btn {
  background: #fff;
  color: #4CAF50;
  border: 1px solid #4CAF50;
  border-radius:0.5em;
  font-size: 0.9em;
  cursor: pointer;
  position: relative;
  z-index: 1001;
  transition: background 0.2s;
}
.details-btn:hover {
  border: 1px solid #ffffff;
  background: #4CAF50;  
  color: #fff;
}
.popup-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0,0,0,0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}
.popup {
  background: #fff;
  border-radius: 12px;
  padding: 2em 2.5em;
  box-shadow: 0 4px 32px rgba(0,0,0,0.25);
  min-width: 260px;
  max-width: 90vw;
  color: #222;
  font-size: 1.1em;
  position: relative;
}
.popup button {
  margin-top: 1em;
  background: #4CAF50;
  color: #fff;
  border: none;
  border-radius: 6px;
  padding: 0.5em 1.2em;
  font-size: 1em;
  cursor: pointer;
  transition: background 0.2s;
}
.popup button:hover {
  background: #388e3c;
}
.camera-zoom {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: rgba(0,0,0,0.35);
  padding: 6px 8px;
  border-radius: 10px;
}
.camera-zoom .details-btn {
  background: #fff;
  color: #087000;
  border: 1px solid rgba(8,112,0,0.15);
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 1.05rem;
  box-shadow: 0 2px 6px rgba(0,0,0,0.12);
}
.camera-zoom .details-btn:hover {
  background: #087000;
  color: #fff;
  border-color: rgba(0,0,0,0.12);
}
.camera-zoom input[type="range"] {
  width: 180px;
  -webkit-appearance: none;
  appearance: none;
  height: 10px;
  background: linear-gradient(90deg,#4caf50,#8bc34a);
  border-radius: 999px;
  outline: none;
  padding: 0;
}
.camera-zoom input[type="range"]::-webkit-slider-runnable-track {
  height: 10px;
  border-radius: 999px;
}
.camera-zoom input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 22px;
  height: 22px;
  background: white;
  border: 3px solid #2e7d32;
  border-radius: 50%;
  margin-top: -6px; /* center thumb */
  box-shadow: 0 2px 6px rgba(0,0,0,0.2);
}
.camera-zoom input[type="range"]::-moz-range-thumb {
  width: 22px;
  height: 22px;
  background: white;
  border: 3px solid #2e7d32;
  border-radius: 50%;
  box-shadow: 0 2px 6px rgba(0,0,0,0.2);
}
.camera-zoom .zoom-value {
  color: #fff;
  font-weight: 700;
  background: rgba(0,0,0,0.4);
  padding: 4px 8px;
  border-radius: 6px;
}
.camera-zoom input[type="range"]:focus { box-shadow: 0 0 0 3px rgba(67,160,71,0.12); }
#loading {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 2em;
  z-index: 200;
}
</style>
