
import re
import streamlit as st

from services.auth_manager import (
    register_user,
    login_user,
    get_current_user,
    get_profile,
    update_profile,
    get_match_statistics,
    sign_out,
    is_google_logged_in
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Profile | FACE OFF!",
    page_icon="👤",
    layout="wide"
)


# --------------------------------------------------
# GOOGLE LOGIN CONFIGURATION CHECK
# --------------------------------------------------

def google_login_configured():

    try:
        auth_config = st.secrets.get("auth", {})

        return bool(
            auth_config.get("client_id")
            and auth_config.get("client_secret")
            and auth_config.get("cookie_secret")
            and auth_config.get("redirect_uri")
        )

    except Exception:
        return False


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("👤 Player Profile")
st.caption(
    "Manage your FACE OFF! account and track your progress."
)

st.divider()


# --------------------------------------------------
# GET CURRENT USER
# --------------------------------------------------

try:
    current_user = get_current_user()

except Exception as error:
    current_user = None

    st.error(
        f"Authentication error: {error}"
    )


# --------------------------------------------------
# LOGGED-IN PROFILE
# --------------------------------------------------

if current_user:

    user_id = current_user.id
    email = current_user.email or ""

    try:
        profile = get_profile(user_id)

    except Exception as error:
        profile = None
        st.error(
            f"Could not load profile: {error}"
        )

    if not profile:

        st.warning(
            "Your account exists, but its profile could not "
            "be loaded. If you just registered, check your "
            "email confirmation and sign in again."
        )

    else:

        # ------------------------------------------
        # PROFILE HEADER
        # ------------------------------------------

        col1, col2 = st.columns([1, 4])

        with col1:

            avatar_url = profile.get("avatar_url")

            if avatar_url:
                try:
                    st.image(
                        avatar_url,
                        width=110
                    )
                except Exception:
                    st.markdown("### 👤")

            else:
                st.markdown("## 👤")

        with col2:

            st.subheader(
                profile["display_name"]
            )

            st.caption(
                f"@{profile['username']}"
            )

            st.caption(email)

            st.success("Registered account")

        st.divider()

        # ------------------------------------------
        # STATISTICS
        # ------------------------------------------

        st.subheader("Your Game Statistics")

        try:
            stats = get_match_statistics(user_id)

            stat1, stat2, stat3, stat4 = st.columns(4)

            stat1.metric(
                "Matches",
                stats["matches"]
            )

            stat2.metric(
                "Wins",
                stats["wins"]
            )

            stat3.metric(
                "Losses",
                stats["losses"]
            )

            stat4.metric(
                "Win Rate",
                f"{stats['win_rate']}%"
            )

            if stats["matches"] == 0:
                st.info(
                    "Your match statistics will appear here "
                    "after completed matches are connected "
                    "to your profile."
                )

        except Exception as error:
            st.warning(
                f"Statistics are temporarily unavailable: {error}"
            )

        st.divider()

        # ------------------------------------------
        # EDIT PROFILE
        # ------------------------------------------

        st.subheader("Edit Profile")

        with st.form("edit_profile_form"):

            new_username = st.text_input(
                "Username",
                value=profile["username"],
                max_chars=20
            )

            new_display_name = st.text_input(
                "Display Name",
                value=profile["display_name"],
                max_chars=40
            )

            new_avatar_url = st.text_input(
                "Avatar Image URL",
                value=profile.get("avatar_url") or "",
                help="Optional. You can add an image URL."
            )

            save_profile = st.form_submit_button(
                "Save Changes",
                use_container_width=True
            )

        if save_profile:

            try:

                update_profile(
                    user_id,
                    new_username,
                    new_display_name,
                    new_avatar_url
                )

                st.success(
                    "Profile updated successfully!"
                )

                st.rerun()

            except Exception as error:

                error_message = str(error)

                if "profiles_username_lower_unique" in error_message:
                    st.error(
                        "That username is already taken."
                    )
                else:
                    st.error(
                        f"Could not update profile: {error}"
                    )

        st.divider()

        # ------------------------------------------
        # SIGN OUT
        # ------------------------------------------

        if st.button(
            "Sign Out",
            use_container_width=True
        ):

            google_session = is_google_logged_in()

            sign_out()

            if google_session:
                st.logout()

            st.rerun()


# --------------------------------------------------
# LOGIN / REGISTRATION SCREEN
# --------------------------------------------------

else:

    st.subheader("Welcome to FACE OFF!")

    st.write(
        "Create an account to keep your player identity "
        "and access your profile across sessions."
    )

    # ----------------------------------------------
    # GOOGLE SIGN-IN
    # ----------------------------------------------

    if google_login_configured():

        if st.button(
            "Continue with Google",
            use_container_width=True
        ):
            st.login()

    else:

        st.info(
            "Google sign-in will become available after "
            "Google OAuth configuration."
        )

    st.divider()

    login_tab, register_tab = st.tabs([
        "Sign In",
        "Create Account"
    ])

    
    # ----------------------------------------------
    # SIGN IN
    # ----------------------------------------------

    with login_tab:

        with st.form("login_form"):

            login_email = st.text_input(
                "Email Address",
                key="login_email"
            )

            login_password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            login_submit = st.form_submit_button(
                "Sign In",
                use_container_width=True
            )

        if login_submit:

            if not login_email or not login_password:

                st.error(
                    "Please enter your email and password."
                )

            else:

                try:

                    login_user(
                        login_email,
                        login_password
                    )

                    st.session_state["faceoff_login_pending"] = True

                except Exception as exc:

                    st.error(
                        f"Login failed: {type(exc).__name__}: {exc}"
                    )

        if st.session_state.get("faceoff_login_pending"):

            st.success(
                "Login successful! Your session is being saved."
            )

            if st.button(
                "Continue to FACE OFF!",
                use_container_width=True
            ):

                st.session_state.pop(
                    "faceoff_login_pending",
                    None
                )

                st.rerun()


    # ----------------------------------------------
    # REGISTER
    # ----------------------------------------------

    with register_tab:

        with st.form("register_form"):

            register_display_name = st.text_input(
                "Display Name",
                max_chars=40,
                key="register_display_name"
            )

            register_username = st.text_input(
                "Username",
                max_chars=20,
                key="register_username",
                help="3–20 characters: lowercase letters, "
                     "numbers and underscores."
            )

            register_email = st.text_input(
                "Email Address",
                key="register_email"
            )

            register_password = st.text_input(
                "Password",
                type="password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                key="confirm_password"
            )

            register_submit = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if register_submit:

            username = register_username.strip().lower()
            display_name = register_display_name.strip()
            email = register_email.strip()

            if not display_name or len(display_name) > 40:

                st.error(
                    "Enter a display name between 1 and 40 characters."
                )

            elif not re.fullmatch(r"[a-z0-9_]{3,20}", username):

                st.error(
                    "Username must contain 3–20 lowercase letters, "
                    "numbers or underscores."
                )

            elif not email or "@" not in email:

                st.error(
                    "Enter a valid email address."
                )

            elif len(register_password) < 8:

                st.error(
                    "Password must contain at least 8 characters."
                )

            elif register_password != confirm_password:

                st.error(
                    "Passwords do not match."
                )

            else:

                try:

                    response = register_user(
                        email,
                        register_password,
                        username,
                        display_name
                    )

                    if response.session:

                        st.success(
                            "Account created successfully!"
                        )

                        st.rerun()

                    else:

                        st.success(
                            "Registration received! Check your "
                            "email for the confirmation link, "
                            "then return here to sign in."
                        )

                except Exception as error:

                    error_message = str(error)

                    if (
                        "profiles_username_lower_unique"
                        in error_message
                        or "duplicate key" in error_message.lower()
                    ):

                        st.error(
                            "That username is already taken. "
                            "Please choose another."
                        )

                    else:

                        st.error(
                            f"Registration failed: {error}"
                        )


# --------------------------------------------------
# GUEST MODE INFORMATION
# --------------------------------------------------

st.divider()

st.caption(
    "You can still play as a guest without registering. "
    "Guest multiplayer remains available through the "
    "Online Multiplayer page."
)
