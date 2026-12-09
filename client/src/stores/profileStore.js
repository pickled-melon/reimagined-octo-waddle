import { defineStore } from "pinia";
import { ref } from 'vue';
import axios from 'axios';
import Cookies from "js-cookie";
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
            const r = await axios.get("/api/profile/me/");
            axios.defaults.headers.common['X-CSRFToken'] = Cookies.get("csrftoken");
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
        })
        await fetchMe();
    }

    async function register(username, password) {
        await axios.post('/api/profile/register/', {
            username: username,
            password: password,
        })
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
            notyf.error('Ошибка проверки 2FA');
            return false;
        }
    }

    function markOtpInactive() {
        otpActive.value = false;
    }

    function checkOtpBeforeAction(router) {
        if (!isAuthenticated.value) return true;
        if (isSuperuser.value) return true;
        if (userRole.value !== 1 && userRole.value !== 2) return true;
        if (!hasOtpSetup.value) {
            notyf.error('Настройте 2FA для выполнения операций');
            router.push('/totp');
            return false;
        }
        if (!otpActive.value) {
            notyf.error('Введите код 2FA');
            router.push('/totp');
            return false;
        }
        return true;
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
        register,
        logout,
        verifyOtp,
        markOtpInactive,
        checkOtpBeforeAction,
    }
})

export default useProfileStore;