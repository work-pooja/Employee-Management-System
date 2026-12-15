import { Routes } from '@angular/router';
import { adminGuard, authGuard, guestGuard } from '../store/auth.guard';
import { AddEmployee } from './add-employee/add-employee';
import { Home } from './home/home';
import { SignIn } from './sign-in/sign-in';
import { SignUp } from './sign-up/sign-up';

export const routes: Routes = [
    {
        path: '',
        redirectTo: '/home',
        pathMatch: 'full'
    },
    {
        path: 'signin',
        component: SignIn,
        canActivate: [guestGuard]
    },
    {
        path: 'signup',
        component: SignUp,
        canActivate: [guestGuard]
    },
    {
        path: 'home',
        component: Home,
        canActivate: [authGuard]
    },
    {
        path: 'add-employee',
        component: AddEmployee,
        canActivate: [adminGuard]
    },
    {
        path: '**',
        redirectTo: '/home'
    }
];
