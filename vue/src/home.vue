<template>
    <div v-if="finalRanking">
        <div class="modal-backdrop" @click="finalRanking = null"></div>
        <div id="final-ranking" role="dialog" aria-modal="true" aria-label="Classement final">
            <div class="modal-header">Classement final</div>
            <div class="modal-body">
                <ol class="final-list">
                    <li v-for="(p, idx) in finalRanking" :key="p.id" class="final-item">
                        <span class="rank">#{{ idx + 1 }}</span>
                        <span class="name">{{ p.name }}</span>
                        <span class="points">{{ p.point || 0 }} pt{{ p.point === 1 ? '' : 's' }}</span>
                    </li>
                </ol>
            </div>
            <div class="modal-footer">
                <button class="btn primary" @click="finalRanking = null">Fermer</button>
            </div>
        </div>
    </div>
    <div v-if="connected && role === 'admin'" id="admin">
        <div class="admin-panel">
            <div class="admin-header">
                <div class="admin-title">Espace administrateur</div>
                <div class="group-code">Code du groupe: <span class="code">{{ user && user.group_id }}</span></div>
            </div>
            <div class="admin-body">
                <div class="users-section">
                    <div class="section-title">Utilisateurs connectés</div>
                    <ul class="admin-list">
                        <li v-for="u in sortedGroupUsers" :key="u.id" class="admin-user">
                            <div class="user-info">
                                <span class="user-name">{{ u.name }}</span>
                                <span class="user-points">{{ u.point || 0 }} pt{{ u.point === 1 ? '' : 's' }}</span>
                            </div>
                            <button class="btn danger small" @click="handleDeleteUser(u.name)">Supprimer</button>
                        </li>
                    </ul>
                    <div v-if="groupInfoError" class="error-text">{{ groupInfoError }}</div>
                </div>
                <div class="admin-actions">
                    <button class="btn danger" @click="handleStopGroup">Arrêter le groupe</button>
                </div>
            </div>
        </div>
    </div>
    <div v-else-if="connected && role === 'user'" id="connected">
        <div class="user-panel">
            <div class="user-header">
                <div class="user-badge">Code: <span class="code">{{ user && user.group_id }}</span></div>
                <div class="user-name-display" v-if="user && user.name">nom: {{ user.name }}</div>
            </div>
            <div class="user-body">
                <div class="user-info">
                    <div class="user-status">Connecté en tant qu'utilisateur</div>
                    <div class="user-points-large"><span class="points-label">Points</span><span class="points-value">{{ user && (user.point || 0) }}</span></div>
                </div>
                <div class="user-camera">
                    <Picture @points-updated="handlePointsUpdated" @user-logged-out="checkUserConnection" />
                </div>
                <div class="user-actions">
                    <button class="btn" @click="handleLeaveGroup">Quitter le groupe</button>
                </div>
            </div>
        </div>
    </div>
    <div v-else-if="!finalRanking" id="not_connected">
        <div class="center-wrapper" :style="{ minHeight: centerHeight ? centerHeight + 'px' : 'auto' }" v-if="!showJoinGroup">
            <div class="buttons">
                <button @click="handleCreateGroup">créer un groupe</button>
                <button @click="showJoinGroup = true">rejoindre un groupe</button>
            </div>
        </div>
            <div v-if="showJoinGroup">
                <div class="modal-backdrop" @click="showJoinGroup = false"></div>
                <div id="join-group-modal" role="dialog" aria-modal="true" aria-label="Rejoindre un groupe">
                    <div class="modal-header">Rejoindre un groupe</div>
                    <div class="modal-body">
                        <label>id du groupe
                            <input v-model="joinGroupId" type="text" />
                        </label>
                        <label>Nom
                            <input v-model="joinGroupName" type="text" />
                        </label>
                        <div v-if="joinGroupError" class="modal-error">{{ joinGroupError }}</div>
                    </div>
                    <div class="modal-footer">
                        <button class="btn primary" @click="handleJoinGroup">Valider</button>
                        <button class="btn" @click="showJoinGroup = false">Annuler</button>
                    </div>
                </div>
            </div>
    </div>
</template>
<script>
    import Picture from './picture.vue';
    export default {
        components: { Picture },
        data() {
            return {
                user: null, // données utilisateur du localStorage
                connected: false,
                role: null, // 'admin' ou 'user'
                showJoinGroup: false,
                joinGroupId: '',
                joinGroupName: '',
                joinGroupError: '',
                groupUsers: [],
                groupInfoError: '',
                groupInfoInterval: null
                ,
                finalRanking: null,
                centerHeight: null
            }
        },
        mounted() {
            this.checkUserConnection();
            this.updateCenterHeight();
            window.addEventListener('resize', this.updateCenterHeight);
        },
        beforeUnmount() {
            this.stopGroupInfoInterval();
            window.removeEventListener('resize', this.updateCenterHeight);
        },
        computed: {
            sortedGroupUsers() {
                // Tri décroissant par points
                return [...this.groupUsers].sort((a, b) => (b.point || 0) - (a.point || 0));
            }
        },
        methods: {
            processCheckResponse(data) {
                // If server returned a check_user-like response, handle it
                if (typeof data === 'object' && data !== null && Object.prototype.hasOwnProperty.call(data, 'connected')) {
                    if (!data.connected) {
                        localStorage.removeItem('findingBirdsUser');
                        this.connected = false;
                        this.role = null;
                        this.user = null;
                        this.stopGroupInfoInterval();
                    } else {
                        // still connected -> update role/points if present
                        if (data.role) this.role = data.role;
                        if (typeof data.point !== 'undefined' && this.user) this.user.point = data.point;
                        if (this.role === 'admin') this.startGroupInfoInterval();
                    }
                    return true;
                }
                return false;
            },
            async checkUserConnection() {
                // Récupère les infos utilisateur du localStorage
                const userData = localStorage.getItem('findingBirdsUser');
                if (!userData) {
                    this.connected = false;
                    this.role = null;
                    this.user = null;
                    this.stopGroupInfoInterval();
                    return;
                }
                let user = null;
                try {
                    user = JSON.parse(userData);
                } catch (e) {
                    localStorage.removeItem('findingBirdsUser');
                    this.connected = false;
                    this.role = null;
                    this.user = null;
                    this.stopGroupInfoInterval();
                    return;
                }
                // Appel API pour vérifier l'existence
                try {
                    const res = await fetch('/api/check_user', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: user.group_id, user_id: user.id })
                    });
                    const data = await res.json();
                    if (data.connected) {
                        this.connected = true;
                        this.role = data.role;
                        // ensure local user object contains name if server provided it
                        if (data.name && (!user.name || user.name !== data.name)) {
                            user.name = data.name;
                            try { localStorage.setItem('findingBirdsUser', JSON.stringify(user)); } catch (e) {}
                        }
                        this.user = user;
                        if (data.role === 'user' && typeof data.point !== 'undefined') {
                            // mettre à jour les points renvoyés par le serveur
                            this.user.point = data.point;
                        }
                        if (data.role === 'admin') {
                            this.startGroupInfoInterval();
                        } else {
                            this.stopGroupInfoInterval();
                        }
                    } else {
                        // Utilisateur non trouvé côté serveur, suppression du localStorage
                        localStorage.removeItem('findingBirdsUser');
                        this.connected = false;
                        this.role = null;
                        this.user = null;
                        this.stopGroupInfoInterval();
                    }
                } catch (e) {
                    // Erreur réseau ou serveur
                    this.connected = false;
                    this.role = null;
                    this.user = null;
                    this.stopGroupInfoInterval();
                }
            },

            async fetchGroupInfo() {
                if (!this.user || this.role !== 'admin') return;
                try {
                    const res = await fetch('/api/get_group_info', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: this.user.group_id, admin_id: this.user.id })
                    });
                    const data = await res.json();
                    if (data.success) {
                        this.groupUsers = data.users || [];
                        this.groupInfoError = '';
                    } else {
                        this.groupInfoError = data.error || 'Erreur lors de la récupération du groupe';
                        this.groupUsers = [];
                    }
                } catch (e) {
                    this.groupInfoError = 'Erreur réseau lors de la récupération du groupe';
                    this.groupUsers = [];
                }
            },

            async handleStopGroup() {
                if (!this.user || this.role !== 'admin') return;
                if (!confirm('Arrêter le groupe ? Cela supprimera le groupe et affichera le classement final.')) return;
                try {
                    const res = await fetch('/api/stop_group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: this.user.group_id, admin_id: this.user.id })
                    });
                    const data = await res.json();
                    if (data.success) {
                                // Only show final ranking modal if server returned a non-empty ranking
                                if (data.ranking && Array.isArray(data.ranking) && data.ranking.length > 0) {
                                    this.finalRanking = data.ranking;
                                } else {
                                    this.finalRanking = null;
                                }
                        this.stopGroupInfoInterval();
                        // supprimer localStorage et marquer non connecté
                        localStorage.removeItem('findingBirdsUser');
                        this.connected = false;
                        this.role = null;
                        this.user = null;
                    } else {
                        // server may return a check_user-like object
                        if (this.processCheckResponse(data)) return;
                        alert('Erreur: ' + (data.error || 'inconnue'));
                    }
                } catch (e) {
                    alert('Erreur réseau lors de l arrêt du groupe');
                }
            },

            startGroupInfoInterval() {
                this.stopGroupInfoInterval(); // Toujours nettoyer avant de démarrer
                this.fetchGroupInfo();
                this.groupInfoInterval = setInterval(() => {
                    this.fetchGroupInfo();
                }, 5000);
            },
            stopGroupInfoInterval() {
                if (this.groupInfoInterval) {
                    clearInterval(this.groupInfoInterval);
                    this.groupInfoInterval = null;
                }
                this.groupUsers = [];
            },

                    updateCenterHeight() {
                        const hdr = document.querySelector('header');
                        const headerHeight = hdr ? hdr.offsetHeight : 0;
                        this.centerHeight = Math.max(0, window.innerHeight - headerHeight);
                    },
            async handleCreateGroup() {
                try {
                    const res = await fetch('/api/create_group', {
                        method: 'POST'
                    });
                    const data = await res.json();
                    if (data.success) {
                        // Stocke l'admin dans le localStorage
                        localStorage.setItem('findingBirdsUser', JSON.stringify({
                            type: 'admin',
                            group_id: data.id,
                            id: data.admin_id
                        }));
                        this.checkUserConnection();
                    } else {
                        alert('Erreur lors de la création du groupe : ' + (data.error || 'inconnue'));
                    }
                } catch (e) {
                    alert('Erreur réseau lors de la création du groupe');
                }
            },
            async handleJoinGroup() {
                this.joinGroupError = '';
                // trim inputs
                this.joinGroupId = String(this.joinGroupId).trim();
                this.joinGroupName = String(this.joinGroupName).trim();
                if (!this.joinGroupId || !this.joinGroupName) {
                    this.joinGroupError = 'Veuillez remplir tous les champs';
                    return;
                }
                try {
                    const res = await fetch('/api/join_group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: Number(this.joinGroupId), name: this.joinGroupName })
                    });
                    const data = await res.json();
                    if (data.success) {
                        // Stocke l'utilisateur dans le localStorage
                        localStorage.setItem('findingBirdsUser', JSON.stringify({
                            type: 'user',
                            group_id: Number(this.joinGroupId),
                            id: data.id,
                            name: this.joinGroupName
                        }));
                        this.showJoinGroup = false;
                        this.joinGroupId = '';
                        this.joinGroupName = '';
                        this.checkUserConnection();
                    } else {
                        // server returns 'nom déjà utilisé' when duplicate
                        if (data.error && data.error.includes('nom')) {
                            this.joinGroupError = 'Ce pseudo est déjà utilisé dans le groupe';
                        } else {
                            this.joinGroupError = data.error || 'Erreur lors de la connexion au groupe';
                        }
                    }
                } catch (e) {
                    this.joinGroupError = 'Erreur réseau lors de la connexion au groupe';
                }
            }
            ,
            handlePointsUpdated(newPoints) {
                if (!this.user) return;
                this.user.point = newPoints;
            }
            ,
            async handleDeleteUser(name) {
                if (!this.user || this.role !== 'admin') return;
                if (!confirm(`Supprimer l'utilisateur ${name} ?`)) return;
                try {
                    const res = await fetch('/api/delete_user', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: this.user.group_id, admin_id: this.user.id, target_user_name: name })
                    });
                    const data = await res.json();
                    if (this.processCheckResponse(data)) return;
                    if (data.success) {
                        // rafraîchir la liste
                        this.fetchGroupInfo();
                    } else {
                        alert('Erreur: ' + (data.error || 'inconnue'));
                    }
                } catch (e) {
                    alert('Erreur réseau lors de la suppression');
                }
            },

            async handleLeaveGroup() {
                if (!this.user) return;
                if (!confirm('Quitter le groupe ?')) return;
                try {
                    const res = await fetch('/api/delete_user', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: this.user.group_id, user_id: this.user.id })
                    });
                        const data = await res.json();
                        if (this.processCheckResponse(data)) return;
                        if (data.success) {
                            localStorage.removeItem('findingBirdsUser');
                            this.connected = false;
                            this.role = null;
                            this.user = null;
                            this.stopGroupInfoInterval();
                        } else {
                            alert('Erreur: ' + (data.error || 'inconnue'));
                        }
                } catch (e) {
                    alert('Erreur réseau lors de la suppression');
                }
            }
        }
    };
    
</script>
<style scoped>
    #not_connected .center-wrapper {
        display: flex;
        justify-content: center;
        align-items: center;
    }
    #not_connected .buttons {
        display: flex;
        gap: 1em;
        justify-content: center;
        align-items: center;
    }
    button {
        padding: 10px 20px;
        margin: 10px;
        font-size: 16px;
        background-color: #4CAF50;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;

    }
    button:hover {
        background-color: #45a049;
    }
    /* Modal styles */
    .modal-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(0,0,0,0.45);
        z-index: 900;
    }
    #join-group-modal {
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 1000;
        max-width: calc(100% - 2rem);
        background: #fbfff9;
        color: #083b00;
        border-radius: 8px;
        box-shadow: 0 12px 36px rgba(0,0,0,0.45);
        overflow: hidden;
        font-family: inherit;
    }
    #join-group-modal .modal-header {
        background: rgb(11,128,0);
        color: white;
        padding: 0.75rem 1rem;
        font-weight: 700;
        text-align: center;
    }
    #join-group-modal .modal-body {
        padding: 1rem;
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
    }
    #join-group-modal label {
        display: flex;
        flex-direction: column;
        font-weight: 600;
        color: #05360a;
    }
    #join-group-modal input {
        margin-top: 0.35rem;
        padding: 0.5rem 0.6rem;
        border: 1px solid #d6d6d6;
        border-radius: 6px;
    }
    #join-group-modal .modal-footer {
        display: flex;
        justify-content: flex-end;
        gap: 0.5rem;
        padding: 0.75rem 1rem;
        background: transparent;
    }
    .modal-error {
        color: #b00020;
        font-size: 0.95rem;
    }
    /* Final ranking modal (uses same visual language) */
    #final-ranking {
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 1000;
        width: 440px;
        max-width: calc(100% - 2rem);
        background: #fbfff9;
        color: #083b00;
        border-radius: 8px;
        box-shadow: 0 12px 36px rgba(0,0,0,0.45);
        overflow: hidden;
        font-family: inherit;
    }
    #final-ranking .modal-header {
        background: rgb(11,128,0);
        color: white;
        padding: 0.75rem 1rem;
        font-weight: 700;
        text-align: center;
    }
    #final-ranking .modal-body {
        padding: 1rem;
    }
    .final-list {
        list-style: none;
        padding: 0;
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    .final-item {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.5rem;
        border-radius: 6px;
        background: rgba(6,64,6,0.03);
    }
    .final-item .rank {
        min-width: 40px;
        text-align: center;
        font-weight: 800;
        color: rgb(6,80,6);
    }
    .final-item .name {
        flex: 1;
        font-weight: 600;
    }
    .final-item .points {
        background: rgb(11,128,0);
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 999px;
        font-weight: 700;
    }
    /* Admin panel styles (harmonized with modals) */
    #admin .admin-panel {
        max-width: 820px;
        margin: 1rem auto;
        background: none; /* match modals' background */
        color: #083b00;
        border-radius: 8px;
        box-shadow: 0 12px 36px rgba(0,0,0,0.12);
        overflow: hidden;
        font-family: inherit;
        border: 1px solid rgba(6,64,6,0.06);
    }
    #admin .admin-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.75rem 1rem;
        background: rgb(11,128,0);
    }
    #admin .admin-title { font-weight: 700; color: white; }
    #admin .group-code .code {
        background: rgba(255,255,255,0.06);
        color: #083b00;
        padding: 0.25rem 0.5rem;
        border-radius: 6px;
        font-weight: 700;
        margin-left: 0.5rem;
        border: 1px solid rgba(6,64,6,0.08);
    }
    #admin .admin-body { padding: 1rem; display: flex; flex-direction: column; gap: 1rem; background: #fbfff9;}
    .admin-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.5rem; }
    .admin-user { display: flex; justify-content: space-between; align-items: center; padding: 0.5rem; border-radius: 6px; background: rgba(6,64,6,0.03); }
    .user-info { display: flex; gap: 0.75rem; align-items: center; }
    .user-name { font-weight: 600; color: #083b00; }
    .user-points { background: rgb(11,128,0); color: white; padding: 0.25rem 0.5rem; border-radius: 999px; font-weight: 700; }
    .error-text { color: #b00020; }
    .admin-actions { display:flex; justify-content:flex-end; }
    /* Button variations */
    .btn.small { padding: 6px 10px; font-size: 14px; }
    .btn.danger { background: #c62828; color: white; }
    .btn.danger:hover { background: #b71c1c; }
    /* Connected (user) panel styles */
    #connected .user-panel {
        max-width: 760px;
        margin: 1rem auto;
        background: none;
        color: #083b00;
        border-radius: 8px;
        box-shadow: 0 12px 36px rgba(0,0,0,0.12);
        border: 1px solid rgba(6,64,6,0.06);
        overflow: hidden;
    }
    #connected .user-header {
        display:flex;
        justify-content:space-between;
        align-items:center;
        padding:0.6rem 1rem;
        background: rgb(11,128,0);
        color: white;
    }
    #connected .user-name-display { margin-left: 1rem; font-weight:700; color: rgba(255,255,255,0.95); }
    #connected .user-title { font-weight:700; }
    #connected .user-badge .code { background: rgba(255,255,255,0.06); color: #083b00; padding:0.2rem 0.4rem; border-radius:6px; margin-left:0.4rem; font-weight:700; }
    #connected .user-body { padding:1rem; display:flex; flex-direction:column; gap:1rem; background: #fff9fb; }
    #connected .user-info { display:flex; justify-content:space-between; align-items:center; gap:1rem; }
    #connected .user-status { font-weight:600; color:#083b00; }
    #connected .user-points-large { display:flex; align-items:center; gap:0.5rem; }
    #connected .points-label { color: rgba(8,59,0,0.8); }
    #connected .points-value { background: rgb(11,128,0); color: white; padding:0.25rem 0.6rem; border-radius:999px; font-weight:800; }
    #connected .user-camera { }
    #connected .user-actions { display:flex; justify-content:flex-end; }
    #connected .user-actions .btn { background: #c62828; color: white; }
    #connected .user-actions .btn:hover { background: #b71c1c; }
</style>