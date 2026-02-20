<template>
  <div id="detections-container" v-if="detections.length && photoTaken">
    <div v-for="(det, idx) in detections" :key="det.id">
      <div
        class="bbox"
        :style="bboxStyle(det.bbox)"
      >
        <span class="bird-label">{{ det.name }}
        <button class="details-btn" @click="showDetails(det)">Détails</button></span>
      </div>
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
    <video v-if="cameraStarted && !photoTaken" ref="video" autoplay playsinline id="video"></video>
    <img v-if="photoTaken" :src="photoData" alt="Photo prise" ref="img" @load="$forceUpdate()" />
    <button v-if="!cameraStarted && !photoTaken" id="takePicture" @click="startCamera">Prendre une photo</button>
    <button v-if="cameraStarted || photoTaken" id="close" @click="stopCamera">✖</button>
    <div v-if="cameraStarted" id="btns">
      <button v-if="photoTaken" id="delete-photo" @click="deletePhoto">✖</button>
      <button v-if="!photoTaken" id="takePhoto" @click="takePhoto"></button>
      <button v-if="photoTaken" id="send-photo" @click="sendPhoto"><img src="./send.svg" alt=""></button>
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
      detections: [],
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
      } catch (err) {
        alert("Impossible d'accéder à la caméra");
        this.cameraStarted = false;
      }
    },

    stopCamera() {
      if (this.videoStream) {
        this.videoStream.getTracks().forEach(t => t.stop());
        this.videoStream = null;
      }

      this.cameraStarted = false;
      this.photoTaken = false;
      this.photoData = null;
      this.detections = [];
      this.popupVisible = false;
      this.selectedDetection = {};
    },

    takePhoto() {
      const video = this.$refs.video;
      const canvas = this.$refs.canvas;

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0);

      //this.photoData = canvas.toDataURL("image/webp");
      this.photoData = "/pleinoiseau.jpg";
      this.photoTaken = true;
    },

    deletePhoto() {
      this.photoTaken = false;
      this.photoData = null;
    },

    async sendPhoto() {
      if (!this.photoData) return;
      this.loading = true;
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
   border-radius: 100%;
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
   position: fixed;
   bottom: 50%;
   left: 50%;
   transform: translate(-50%, 50%);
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
  pointer-events: auto;
  background: none;
  z-index: 21;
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
  z-index: 2; 
}
.details-btn {
  background: #fff;
  color: #4CAF50;
  border: 1px solid #4CAF50;
  border-radius:0.5em;
  font-size: 0.9em;
  cursor: pointer;
  z-index: 2;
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
