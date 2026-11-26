package com.pires.RegistroDeGastos.Model;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;



@Entity
@Table(name = "users")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class User {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    private  String name;
    private  String number_cellphone;
    private  String email;
    private  String password;
    private Boolean emailVerified = false; // modifica: coluna email_verified é boolean NOT NULL no banco
    private Boolean phoneVerified = false; // modifica: coluna phone_verified é boolean NOT NULL no banco
    private Boolean active = true; // modifica: usuário novo já entra ativo

}
