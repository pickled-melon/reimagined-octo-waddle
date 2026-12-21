import { defineStore } from "pinia";
import { ref } from 'vue';
import axios from 'axios';
import notyf from '@/notify';

const useProfileStore = defineStore('profileStore', () => {

    const isAuthenticated = ref(false);
    const userName = ref(null);
    const isSuperuser = ref(false);
    const userRole = ref(0);
    const hasOtpSetup = ref(false);
    const otpActive = ref(false);

    async function fetchMe() {
        try {
            const r = await axios.get("/api/profile/me/", { skipErrorToast: true });
            isAuthenticated.value = r.data.is_authenticated;
            userName.value = r.data.is_authenticated ? r.data.username : null;
            isSuperuser.value = r.data.is_superuser || false;
            userRole.value = r.data.role || 0;
            hasOtpSetup.value = r.data.has_totp_setup || false;
            otpActive.value = (r.data.totp_remaining || 0) > 0;
        } catch (e) {
            isAuthenticated.value = false;
            otpActive.value = false;
        }
    }

    async function login(username, password) {
        await axios.post('/api/profile/login/', {
            username: username,
            password: password,
        }, { skipErrorToast: true })
        await fetchMe();
    }

    async function logout() {
        otpActive.value = false;
        hasOtpSetup.value = false;
        await axios.post("/api/profile/logout/")
        await fetchMe();
    }

    async function verifyOtp(code) {
        try {
            const r = await axios.post('/api/profile/validate-totp/', { key: code });
            if (r.data.status === 'ok') {
                hasOtpSetup.value = true;
                otpActive.value = true;
                notyf.success('2FA подтверждена на 10 минут');
                return true;
            }
            otpActive.value = false;
            notyf.error('Неверный код');
            return false;
        } catch (error) {
            otpActive.value = false;
            return false;
        }
    }

    function markOtpInactive() {
        otpActive.value = false;
    }

    return {
        isAuthenticated,
        userName,
        isSuperuser,
        userRole,
        hasOtpSetup,
        otpActive,
        fetchMe,
        login,
        logout,
        verifyOtp,
        markOtpInactive,
    }
})

export default useProfileStore;