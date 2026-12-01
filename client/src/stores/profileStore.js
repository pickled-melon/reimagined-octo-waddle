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
    const otpExpiresIn = ref(0);
    let otpTimer = null;

    function stopOtpTimer() {
        if (otpTimer) {
            clearInterval(otpTimer);
            otpTimer = null;
        }
    }

    function startOtpTimer(seconds) {
        stopOtpTimer();
        otpExpiresIn.value = seconds;
        otpActive.value = true;
        otpTimer = setInterval(() => {
            otpExpiresIn.value--;
            if (otpExpiresIn.value <= 0) {
                stopOtpTimer();
                otpActive.value = false;
                otpExpiresIn.value = 0;
                notyf.error('Сессия 2FA истекла');
            }
        }, 1000);
    }

    async function fetchMe() {
        try {
            const r = await axios.get("/api/profile/me/");
            axios.defaults.headers.common['X-CSRFToken'] = Cookies.get("csrftoken");
            isAuthenticated.value = r.data.is_authenticated;
            userName.value = r.data.is_authenticated ? r.data.username : null;
            isSuperuser.value = r.data.is_superuser || false;
            userRole.value = r.data.role || 0;
            hasOtpSetup.value = r.data.has_totp_setup || false;
            if (r.data.totp_remaining > 0) {
                startOtpTimer(r.data.totp_remaining);
            } else {
                stopOtpTimer();
                otpActive.value = false;
                otpExpiresIn.value = 0;
            }
        } catch (e) {
            stopOtpTimer();
            isAuthenticated.value = false;
            otpActive.value = false;
            otpExpiresIn.value = 0;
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
        stopOtpTimer();
        otpActive.value = false;
        otpExpiresIn.value = 0;
        hasOtpSetup.value = false;
        await axios.post("/api/profile/logout/")
        await fetchMe();
    }

    async function verifyOtp(code) {
        try {
            const r = await axios.post('/api/profile/validate-totp/', { key: code });
            if (r.data.status === 'ok') {
                hasOtpSetup.value = true;
                startOtpTimer(600);
                notyf.success('2FA подтверждена на 10 минут');
                return true;
            }
            notyf.error('Неверный код');
            return false;
        } catch (error) {
            notyf.error('Ошибка проверки 2FA');
            return false;
        }
    }

    async function logoutOtp() {
        try {
            await axios.post('/api/profile/logout-totp/');
        } catch (error) {
        }
        stopOtpTimer();
        otpActive.value = false;
        otpExpiresIn.value = 0;
        notyf.success('Сессия 2FA завершена');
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
        otpExpiresIn,
        fetchMe,
        login,
        register,
        logout,
        verifyOtp,
        logoutOtp,
        checkOtpBeforeAction,
    }
})

export default useProfileStore;
