package com.pires.RegistroDeGastos.Repository;

import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;

import com.pires.RegistroDeGastos.Model.User;

public interface UserRepository extends JpaRepository<User, Long> {

    Optional<User> findByEmail(String email); 

    boolean existsByEmail(String email); // modifica: impede cadastrar e-mail duplicado
}
