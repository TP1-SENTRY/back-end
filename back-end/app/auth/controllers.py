"""
Authentication and user synchronization endpoints.

Allows Flutter app to:
1. Sync Firebase user info to backend after Google Sign-In
2. Create user if doesn't exist (email-based check)
3. Return JWT token if email/password auth needed later
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.orm import Session
from app.core.database import get_session
from app.core.security import get_current_user_from_firebase
from app.users.infrastructure.schemas import UserCreateSchema, UserReadSchema
from app.users.infrastructure.models import UserModel
from app.users.domain.enums import UserRole
from datetime import datetime

router = APIRouter(prefix="/auth", tags=["auth"])


class SyncFirebaseUserSchema(BaseModel):
    full_name: Optional[str] = None
    email: EmailStr
    create_user: Optional[bool] = False


@router.post("/sync-firebase-user", response_model=UserReadSchema)
def sync_firebase_user(
    payload: SyncFirebaseUserSchema = Body(None),
    db: Session = Depends(get_session),
    firebase_user = Depends(get_current_user_from_firebase),
):
    """
    Sincronizar usuario desde Firebase al backend.
    
    Si el usuario existe (por email), devuelve ese usuario.
    Si no existe, crea uno nuevo.
    
    Requiere: Authorization: Bearer <firebase_id_token>
    
    Args:
        full_name: Nombre completo del usuario (viene de Firebase)
        email: Email del usuario (viene de Firebase)
        db: Database session
        firebase_user: Usuario verificado desde Firebase token
    
    Returns:
        UserReadSchema con datos del usuario
    """
    try:
        # Si el cliente no envió body, usar datos del token
        if payload is None:
            full_name = firebase_user.get('name') or ''
            email = firebase_user.get('email')
        else:
            full_name = payload.full_name or firebase_user.get('name') or ''
            email = payload.email

        if firebase_user.get("email") != email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email mismatch with Firebase token",
            )

        # Buscar usuario por email
        user = db.query(UserModel).filter(UserModel.email == email).first()

        if user:
            # Usuario ya existe: devolver sin cambios
            return UserReadSchema.from_orm(user)

        # Usuario nuevo: únicamente crear si cliente explicitó create_user=True
        if not payload or not getattr(payload, 'create_user', False):
            # No crear automáticamente; informar que no existe
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found. Call with create_user=true to create.",
            )

        # Crear registro con role=None para que la app solicite selección
        new_user = UserModel(
            email=email,
            full_name=full_name,
            role=None,
            created_at=datetime.utcnow(),
        )
        try:
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            print(f"✅ New user created: {email}")
            return UserReadSchema.from_orm(new_user)
        except Exception as e:
            # Manejar específicamente IntegrityError por constraint NOT NULL en role
            from sqlalchemy.exc import IntegrityError

            if isinstance(e, IntegrityError) and 'users.role' in str(e):
                # Fallback: intentar crear con role vacío para esquivar constraint
                db.rollback()
                try:
                    new_user.role = ''
                    db.add(new_user)
                    db.commit()
                    db.refresh(new_user)
                    print(f"⚠️ Created user with empty role due to DB constraint: {email}")
                    return UserReadSchema.from_orm(new_user)
                except Exception as e2:
                    db.rollback()
                    print(f"❌ Fallback creation also failed: {e2}")
                    raise
            else:
                db.rollback()
                print(f"❌ Error creating user: {e}")
                raise

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error syncing Firebase user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error syncing user: {str(e)}",
        )


@router.get("/current-user", response_model=UserReadSchema)
def get_current_user(
    db: Session = Depends(get_session),
    firebase_user=Depends(get_current_user_from_firebase),
):
    """
    Obtener datos del usuario actual (desde Firebase token).
    
    Requiere: Authorization: Bearer <firebase_id_token>
    
    Returns:
        UserReadSchema con datos del usuario sincronizado
    """
    try:
        email = firebase_user.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No email in Firebase token",
            )

        user = db.query(UserModel).filter(UserModel.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found. Please sync first.",
            )

        return UserReadSchema.from_orm(user)

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


class RoleUpdateSchema(BaseModel):
    role: Optional[str] = None


@router.patch("/update-user-role", response_model=UserReadSchema)
def update_user_role(
    payload: RoleUpdateSchema = Body(...),
    db: Session = Depends(get_session),
    firebase_user=Depends(get_current_user_from_firebase),
):
    role = payload.role
    """
    Actualizar el rol del usuario actual.
    
    Roles válidos: ADMIN, SECURITY
    
    Requiere: Authorization: Bearer <firebase_id_token>
    
    Args:
        role: Nuevo rol (ADMIN o SECURITY)
        db: Database session
        firebase_user: Usuario verificado desde Firebase token
    
    Returns:
        UserReadSchema con datos actualizados del usuario
    """
    try:
        email = firebase_user.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No email in Firebase token",
            )

        user = db.query(UserModel).filter(UserModel.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found. Please sync first.",
            )

        # Si no se envía rol, no actualizar (permitir que cualquier usuario gmail use la app)
        if role is None:
            return UserReadSchema.from_orm(user)

        # Validar rol
        valid_roles = [e.value for e in UserRole]
        if role not in valid_roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Valid roles: {', '.join(valid_roles)}",
            )

        # Actualizar rol
        user.role = role
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)

        print(f"✅ User {email} role updated to {role}")
        return UserReadSchema.from_orm(user)

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Error updating user role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
